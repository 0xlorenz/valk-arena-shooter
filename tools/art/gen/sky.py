"""4096x2048 night sky + city panorama"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *; import arena
reset(); arena.build(live=False,ringson=False,plasmaon=False,props=False,neons=False)
for o in list(bpy.context.scene.objects):
    if o.type in('MESH','CURVE','FONT') :
        me=o.data; names=[x.name.split('.')[0] if x else '' for x in me.materials]
        if 'a_city' in names: continue
        far=o.type=='MESH' and len(me.vertices) and max((o.matrix_world@v.co).to_2d().length for v in me.vertices)>45
        if not far: bpy.data.objects.remove(o); continue
        import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[v for v in bm.verts if (o.matrix_world@v.co).to_2d().length<40],context='VERTS'); bm.to_mesh(me); bm.free()
arena.sky(); c=bpy.data.cameras.new('p'); c.type='PANO'; c.panorama_type='EQUIRECTANGULAR'; c.clip_end=2000; o=bpy.data.objects.new('p',c); bpy.context.scene.collection.objects.link(o); o.location=G(0,6,0); o.rotation_euler=(rad(90),0,0); bpy.context.scene.camera=o; render(OUT+'/sky.exr',4096,2048,24)
