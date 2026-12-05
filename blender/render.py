import bpy, sys, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
out = sys.argv[2]; view = sys.argv[3] if len(sys.argv) > 3 else 'front'
res = int(sys.argv[4]) if len(sys.argv) > 4 else 500
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_x = int(res * 0.8); sc.render.resolution_y = res
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'

# ceramic like the site
cm = bpy.data.materials.get('CeramicGlaze.001')
if cm and cm.node_tree:
    b = cm.node_tree.nodes.get('Principled BSDF')
    if b:
        b.inputs['Base Color'].default_value = (0.78, 0.80, 0.74, 1)
        b.inputs['Roughness'].default_value = 0.25

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.002, 0.018, 0.025, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0

def light(kind, loc, color, energy, size=1.0):
    L = bpy.data.lights.new(kind + str(loc), kind); L.color = color; L.energy = energy
    if kind == 'AREA': L.size = size
    else: L.shadow_soft_size = size
    o = bpy.data.objects.new(L.name, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0.7, -0.8, 2.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
light('POINT', (0.4, -0.8, 7.2), (1.0, 0.92, 0.75), 900, 0.3)       # warm bulb above
light('AREA', (-9, 4, 4), (0.25, 0.75, 0.8), 1400, 6)                # teal key from viewer-left
light('AREA', (6, -6, 6), (0.1, 0.4, 0.6), 1200, 6)                  # cold rim behind
light('AREA', (-8, -5, -2), (0.4, 0.55, 0.5), 500, 6)                # low fill

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
tgt = Vector((0.6, -0.8, 2.6))
if view == 'front': d = Vector((-1, 0.0, 0.12))
elif view == 'three': d = Vector((-1, 0.7, 0.45))
else: d = Vector((-0.3, 1, 0.3))
cam.location = tgt + d.normalized() * 24
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
