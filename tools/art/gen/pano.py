"""Reflection probe panorama (pillars, reactor and rings hidden: the shader adds the plasma column analytically)."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *; import arena
reset(); LOD.update(minbev=.0125,seg=1); arena.build(live=False,ringson=False,plasmaon=False,pillars=False,core=False); arena.lights(); arena.spots(); arena.sky()
c=bpy.data.cameras.new('p'); c.type='PANO'; c.panorama_type='EQUIRECTANGULAR'; o=bpy.data.objects.new('p',c); bpy.context.scene.collection.objects.link(o); o.location=G(0,3,0); o.rotation_euler=(rad(90),0,0); bpy.context.scene.camera=o
bpy.context.scene.render.threads=10; render(OUT+'/pano.exr',1536,768,64)
