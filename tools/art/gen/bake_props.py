"""Bakes one prop's procedural materials to a texture atlas. argv: name size spp outdir"""
import sys,time,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *; from export import *; import weapons as W,actors,arena,bc,bmesh
name,SZ,SPP,OD=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; reset(); SS=2 if SZ<=1024 else 1; R=SZ*SS
if name in('rocket','shock','flak'): getattr(W,name)(W.mats()).done(); conv=False
elif name=='fighter': LOD.update(seg=1); actors.fighter(actors.fmats()); conv=True
elif name=='ring': b=arena.A('ring'); arena.ring(b,arena.mats()); b.done(); conv=True
o=join(realize([x for x in bpy.context.scene.objects if x.type=='MESH'])); me=o.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]); bm.to_mesh(me); bm.free()
uv=unwrap(me,R); s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.use_denoising=False; s.render.threads_mode='FIXED'; s.render.threads=int(os.environ.get('RT','12')); bk=s.render.bake; bk.margin=2; bk.margin_type='EXTEND'; bk.normal_space='TANGENT'
w=bpy.data.worlds.new('w'); s.world=w
im=bpy.data.images.new('B',R,R,float_buffer=True,alpha=False); im.colorspace_settings.name='Non-Color'; mats=[x for x in me.materials]; seen=set(); info={}
for x in mats:
    if x.name in seen: continue
    seen.add(x.name); t=x.node_tree; i=t.nodes.new('ShaderNodeTexImage'); i.image=im; t.nodes.active=i
    info[x.name]=dict(out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL'),bsdf=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None),em=next((n for n in t.nodes if n.type=='EMISSION'),None),tmp=t.nodes.new('ShaderNodeEmission'))
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
T0=time.time()
def bake(kind,spp):
    c.samples=spp; bpy.ops.object.bake(type=kind); a=np.empty(R*R*4,np.float32); print(kind,spp,round(time.time()-T0,1),flush=True); im.pixels.foreach_get(a); a=a.reshape(R,R,4)[::-1,:,:3].copy(); return bc.half(a) if SS==2 else a
def channel(sockname,scalar,emval):
    for n in seen:
        x=bpy.data.materials[n]; t=x.node_tree; f=info[n]; q=f['tmp']; [t.links.remove(l) for l in list(q.inputs[0].links)+list(q.inputs[1].links)]; q.inputs[1].default_value=1
        if f['bsdf'] and sockname:
            k=f['bsdf'].inputs[sockname]
            if k.is_linked: t.links.new(k.links[0].from_socket,q.inputs[0])
            else: v=k.default_value; q.inputs[0].default_value=C(v) if scalar else tuple(v)
        elif f['bsdf']: q.inputs[0].default_value=C(0)
        elif sockname is None:   # true emission
            for a in(0,1):
                k=f['em'].inputs[a]
                if k.is_linked: t.links.new(k.links[0].from_socket,q.inputs[a])
                else: q.inputs[a].default_value=k.default_value
        else: q.inputs[0].default_value=C(emval)
        t.links.new(q.outputs[0],f['out'].inputs[0])
nor=bake('NORMAL',max(4,SPP//2)); ao=bake('AO',SPP*3)[...,0]
channel('Base Color',False,.02); base=bake('EMIT',SPP); channel('Roughness',True,.3); ro=bake('EMIT',SPP)[...,0]; channel('Metallic',True,0.); mt=bake('EMIT',SPP)[...,0]; channel(None,False,0.); em=bake('EMIT',4)
os.makedirs(OD+'/textures',exist_ok=True); os.makedirs(OD+'/meshes',exist_ok=True); T=lambda n:f'{OD}/textures/{name}_{n}.tex'
bc.tex(T('albedo'),'bc7',np.clip(base,0,1)**(1/2.2)*255,'srgb'); bc.tex(T('normal'),'bc5',np.clip(nor,0,1)*255,'nrm'); bc.tex(T('orm'),'bc7',np.dstack([np.clip(ao*1.15,0,1),np.clip(ro,0,1),np.clip(mt,0,1)])*255); bc.tex(T('emissive'),'bc7',np.sqrt(np.clip(em,0,64)/64)*255)
me.calc_tangents(uvmap='LM'); P=polys(me); tan=np.empty(len(me.loops)*3,np.float32); me.loops.foreach_get('tangent',tan); sg=get(me,'loops','bitangent_sign'); u,t=compact(tris(me)); pos=P['co'][P['lv']]
if name=='fighter':      # one atlas, one mesh per part, each moved back to its own joint
    lx=pos[u][:,0]; part=np.round(lx/1.5).astype(int)
    for i,n in enumerate(actors.FIGHTER):
        k=part[t[:,0]]==i; q,tt=compact(t[k]); c=u[q]; p0=pos[c]-np.array([i*1.5,0,0],np.float32); X=np.array([-1,1,1],np.float32)
        write_mesh(f'{OD}/meshes/fighter_{n}.mesh',p0,corner_normals(me)[c],tan.reshape(-1,3)[c],sg[c],uv[c],tris=tt,conv=conv)
        if i>2: write_mesh(f'{OD}/meshes/fighter_{n}_r.mesh',p0*X,corner_normals(me)[c]*X,tan.reshape(-1,3)[c]*X,-sg[c],uv[c],tris=tt[:,::-1],conv=conv)     # mirrored for its right side
else: write_mesh(f'{OD}/meshes/{name}.mesh',pos[u],corner_normals(me)[u],tan.reshape(-1,3)[u],sg[u],uv[u],tris=t,conv=conv)
from PIL import Image; Image.fromarray((np.clip(np.hstack([base[::4,::4]**(1/2.2),nor[::4,::4],np.dstack([ao,ro,mt])[::4,::4],np.sqrt(em/64)[::4,::4]]),0,1)*255).astype('u1')).save(f'{OUT}/bk_{name}.png')
