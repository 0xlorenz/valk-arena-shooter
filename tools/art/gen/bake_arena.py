"""Builds DM-Aether, unwraps + bakes lightmap, per-vertex light and probe grid. argv: lm_size spp out.npz [quick]"""
import sys,time,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *; from export import *; import arena
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
SZ,SPP,DST=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; T0=time.time(); reset(); LOD.update(minbev=.0125,seg=1)
def log(*a): print(f'[{time.time()-T0:.0f}s]',*a,flush=True)
m=arena.build(live=False,ringson=False,plasmaon=True); arena.lights(); arena.spots(); arena.sky(moon=False)
LMM=['a_floor','a_tread','a_stone','a_brick','a_trim']; VTM=['a_trimd','a_rust','a_black']; PROP=['Barrel_01','military_crate_m_01']
ob=lambda names:[o for o in bpy.context.scene.objects if o.type in('MESH','CURVE','FONT') and o.active_material and o.active_material.name.split('.')[0] in names]
for o in ob(['a_city','fog']): bpy.data.objects.remove(o)
def strip(o,keep):
    import bmesh
    bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.faces[i] for i in np.nonzero(~keep)[0]],context='FACES'); bm.to_mesh(o.data); bm.free()
# lightmapped set
lm=join(realize(ob(LMM))); names=[x.name for x in lm.data.materials]; P=polys(lm.data); c,n=P['c'],P['n']; isf=np.isin(P['mi'],[i for i,x in enumerate(names) if x in('a_floor','a_tread')])
hid=isf&(c[:,2]<.02)&(n[:,2]<.5)
for a in(0,1): hid|=(np.abs(c[:,a])>22.9)&(n[:,a]*np.sign(c[:,a])>.5)
hid|=(c[:,2]<-1.4)|((c[:,2]<.01)&(n[:,2]<-.5))
import bmesh
cn=corner_normals(lm.data)
lm.data.attributes.new('cn','FLOAT_VECTOR','CORNER').data.foreach_set('vector',cn.ravel()); strip(lm,~hid); P=polys(lm.data); log('lightmapped polys',len(P['ls']),'culled',hid.sum())
npo=len(P['ls']); pol=np.repeat(np.arange(npo),P['lt']); ax=np.abs(P['n']).argmax(1); key=ax*2+(P['n'][np.arange(npo),ax]>0)
o=np.argsort(P['le'],kind='stable'); e=P['le'][o]; p=pol[o]; j=np.nonzero(e[1:]==e[:-1])[0]; a,b=p[j],p[j+1]; k=key[a]==key[b]
nc,ch=connected_components(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(npo,npo)),directed=False); log('charts',nc)
co=P['co'][P['lv']]; la=ax[pol]; lc=ch[pol]; pr=np.where((la==0)[:,None],co[:,[1,2]],np.where((la==1)[:,None],co[:,[0,2]],co[:,[0,1]]))
lo=np.full((nc,2),1e9); hi=np.full((nc,2),-1e9); np.minimum.at(lo,lc,pr); np.maximum.at(hi,lc,pr); ext=hi-lo; rot=ext[:,1]>ext[:,0]
w=np.where(rot,ext[:,1],ext[:,0]); h=np.where(rot,ext[:,0],ext[:,1])
def packit(d):
    W=np.minimum(np.ceil(w*d),SZ-4).astype(int)+3; H=np.ceil(h*d).astype(int)+3; od=np.lexsort((-W,-H)); X=np.zeros(nc,int); Y=np.zeros(nc,int); x=y=rh=0
    for i in od:
        if x+W[i]>SZ: y+=rh; x=0; rh=0
        if rh==0: rh=H[i]
        X[i]=x; Y[i]=y; x+=W[i]
        if y+H[i]>SZ: return None
    return X,Y,W,H
A,Bd=1.,200.
for _ in range(14):
    mid=(A+Bd)/2
    if packit(mid): A=mid
    else: Bd=mid
X,Yp,W,H=packit(A); log(f'texels/m {A:.1f}')
q=pr-lo[lc]; q=np.where(rot[lc][:,None],q[:,::-1],q); sc=np.minimum(A,(SZ-4)/np.maximum(w,1e-6))[lc]
uv=np.stack([X[lc]+1.5+q[:,0]*sc,Yp[lc]+1.5+q[:,1]*A],1)/SZ
L=lm.data.uv_layers.new(name='LM'); L.data.foreach_set('uv',uv.astype(np.float32).ravel()); lm.data.uv_layers.active=L
# vertex-lit set, long edges subdivided
def vtx(names,maxlen):
    s=join(realize(ob(names))); me=s.data
    me.attributes.new('cn','FLOAT_VECTOR','CORNER').data.foreach_set('vector',corner_normals(me).ravel())
    bm=bmesh.new(); bm.from_mesh(me)
    for _ in range(6):
        E=[e for e in bm.edges if e.calc_length()>maxlen]
        if not E: break
        bmesh.ops.subdivide_edges(bm,edges=E,cuts=1)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]); bm.to_mesh(me); bm.free(); return s
vt=vtx(VTM,1.5); log('vertex-lit polys',len(vt.data.polygons)); pp=vtx(PROP,9.)
# probe grid: 6 tiny faces per point = ambient cube
GX,GY,GZ=14,6,14; gx=np.linspace(-20.8,20.8,GX); gy=np.linspace(.5,11.5,GY); gz=np.linspace(-20.8,20.8,GZ); V_=[];F_=[]
for y in gy:
    for z in gz:
        for x in gx:
            c0=G(x,y,z)
            for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                g=G(*d); u=V((0,0,1)) if abs(g.z)<.5 else V((1,0,0)); r=g.cross(u); i=len(V_); q0=c0+g*.03
                V_+=[(q0+(r*math.cos(t)+u*math.sin(t))*-.01)[:] for t in(0,2.094,4.189)]; F_.append((i,i+1,i+2))
me=bpy.data.meshes.new('pg'); me.from_pydata(V_,[],F_); pg=bpy.data.objects.new('pg',me); bpy.context.scene.collection.objects.link(pg)
gg=np.array([G(*d)[:] for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))]); nn=polys(me)['n']; flip=(nn*np.tile(gg,(len(nn)//6,1))).sum(1)<0
if flip.any(): me.flip_normals() if flip.all() else print('MIXED PROBE NORMALS')
# plain diffuse stand-ins for the bake
AL=dict(a_floor=(.15,.155,.165),a_tread=(.13,.14,.15),a_stone=(.16,.17,.185),a_brick=(.14,.11,.10),a_trim=(.15,.16,.18),a_trimd=(.09,.095,.105),a_rust=(.11,.08,.06),a_black=(.02,.02,.02),gothic_statue=(.30,.27,.20),Barrel_01=(.25,.05,.04),military_crate_m_01=(.14,.15,.09))
def diffuse(mt,c):
    mt.use_nodes=True; t=mt.node_tree; t.nodes.clear(); o=t.nodes.new('ShaderNodeOutputMaterial'); d=t.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=C(*c); t.links.new(d.outputs[0],o.inputs[0]); return t
im=bpy.data.images.new('LM',SZ,SZ,float_buffer=True,alpha=False)
for x in bpy.data.materials:
    b=x.name.split('.')[0]
    if b in AL: t=diffuse(x,AL[b]); i=t.nodes.new('ShaderNodeTexImage'); i.image=im; t.nodes.active=i
pm=bpy.data.materials.new('pgm'); diffuse(pm,(.5,.5,.5)); me.materials.append(pm)
s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.max_bounces=5; c.diffuse_bounces=4; c.sample_clamp_indirect=6; c.use_denoising=False; c.caustics_reflective=False; c.caustics_refractive=False
s.render.threads_mode='FIXED'; s.render.threads=int(os.environ.get('RT','12')); bk=s.render.bake; bk.use_pass_direct=True; bk.use_pass_indirect=True; bk.use_pass_color=False; bk.margin=2; bk.margin_type='EXTEND'
def bake(o,spp,target):
    c.samples=spp; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; bk.target=target
    if target=='VERTEX_COLORS': A_=o.data.color_attributes.new('BK','FLOAT_COLOR','CORNER'); o.data.color_attributes.active_color=A_
    bpy.ops.object.bake(type='DIFFUSE'); log('baked',o.name,target)
bake(pg,SPP*6,'VERTEX_COLORS'); bake(pp,SPP*4,'VERTEX_COLORS'); bake(vt,SPP*7,'VERTEX_COLORS'); bake(lm,SPP,'IMAGE_TEXTURES')
D={}
def col(o): a=np.empty(len(o.data.loops)*4,np.float32); o.data.color_attributes['BK'].data.foreach_get('color',a); return a.reshape(-1,4)[:,:3]
D['probe']=col(pg).reshape(GY,GZ,GX,6,3,3).mean(4); px=np.empty(SZ*SZ*4,np.float32); im.pixels.foreach_get(px); D['lm']=px.reshape(SZ,SZ,4)[...,:3].astype(np.float16)
for tag,o in(('L',lm),('V',vt),('P',pp)):
    me=o.data; P=polys(me); t=tris(me); tp=np.empty(len(me.loop_triangles),np.int32); me.loop_triangles.foreach_get('polygon_index',tp); a=np.empty(len(me.loops)*3,np.float32); me.attributes['cn'].data.foreach_get('vector',a)
    D[tag+'pos']=P['co'][P['lv']]; D[tag+'cn']=a.reshape(-1,3); D[tag+'pn']=np.repeat(P['n'],P['lt'],0); D[tag+'tri']=t; D[tag+'mat']=P['mi'][tp]; D[tag+'names']=np.array([x.name.split('.')[0] for x in me.materials]); D[tag+'pol']=np.repeat(np.arange(len(P['ls'])),P['lt'])
    if tag!='L': D[tag+'col']=col(o)
    if tag=='P':
        me.calc_tangents(uvmap=me.uv_layers[0].name); g=np.empty(len(me.loops)*3,np.float32); me.loops.foreach_get('tangent',g); D['Ptan']=g.reshape(-1,3); D['Psgn']=get(me,'loops','bitangent_sign'); u=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',u); D['Puv']=u.reshape(-1,2)
D['Luv']=uv.astype(np.float32); np.savez(DST,**D); log('saved',DST)
