import bpy, sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
C=Vector((0.75,-0.85,2.7)); S=Vector((float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[4])))
for o in bpy.data.objects:
    if o.type=='MESH' and o.name.startswith('NM_') and o.name!='NM_InnerGlow':
        for v in o.data.vertices:
            d=v.co-C; v.co=C+Vector((d.x*S.x,d.y*S.y,d.z*S.z))
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2], compress=True)
