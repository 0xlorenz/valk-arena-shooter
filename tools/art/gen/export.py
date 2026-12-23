"""Shared mesh export: evaluated Blender geometry -> numpy polygons -> .mesh files (44-byte vertices, game space)."""
import numpy as np,struct
from lib import *
def realize(objs):
    dg=bpy.context.evaluated_depsgraph_get(); dg.update(); out=[]
    for o in objs:
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); me.transform(o.matrix_world)
        n=bpy.data.objects.new(o.name+'_x',me); bpy.context.scene.collection.objects.link(n); out.append(n)
    for o in objs: bpy.data.objects.remove(o)
    return out
def join(objs):
    if len(objs)>1:
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.join()
    return objs[0]
def get(me,coll,attr,dim=1,dt=np.float32):
    c=getattr(me,coll); a=np.empty(len(c)*dim,dt); c.foreach_get(attr,a); return a.reshape(-1,dim) if dim>1 else a
def polys(me):
    return dict(ls=get(me,'polygons','loop_start',1,np.int32),lt=get(me,'polygons','loop_total',1,np.int32),n=get(me,'polygons','normal',3),c=get(me,'polygons','center',3),mi=get(me,'polygons','material_index',1,np.int32),
        lv=get(me,'loops','vertex_index',1,np.int32),le=get(me,'loops','edge_index',1,np.int32),co=get(me,'vertices','co',3))
def corner_normals(me):
    a=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',a); return a.reshape(-1,3)
def boxuv(co,pn,scale):
    """box projection. returns uv (v up), tangent, sign; co/pn per loop in blender space"""
    ax=np.abs(pn).argmax(1); s=np.sign(pn[np.arange(len(pn)),ax]); s[s==0]=1
    x,y,z=co.T; uv=np.where((ax==0)[:,None],np.stack([y*s,z],1),np.where((ax==1)[:,None],np.stack([-x*s,z],1),np.stack([x,y*s],1)))*scale
    T=np.zeros_like(co); T[ax==0,1]=s[ax==0]; T[ax==1,0]=-s[ax==1]; T[ax==2,0]=1; return uv,T,np.ones(len(co),np.float32)
def togame(v): return np.stack([v[:,0],v[:,2],-v[:,1]],1)
def write_mesh(path,pos,nrm,tan,sign,uv,uv2=None,light=None,wear=None,tris=None,conv=True):
    """per-corner arrays + tris (corner indices); welds and writes"""
    n=len(pos); 
    if conv: pos,nrm,tan=togame(pos),togame(nrm),togame(tan)
    nrm=nrm/np.maximum(np.linalg.norm(nrm,axis=1,keepdims=True),1e-6); tan=tan/np.maximum(np.linalg.norm(tan,axis=1,keepdims=True),1e-6)
    dt=np.dtype([('p','<f4',3),('n','<i2',4),('t','i1',4),('uv','<f4',2),('uv2','<u2',2),('l','<f2',4)]); assert dt.itemsize==44
    v=np.zeros(n,dt); v['p']=np.round(pos,5); v['n'][:,:3]=np.round(nrm*32767); v['n'][:,3]=0 if wear is None else np.clip(wear,0,1)*32767
    v['t'][:,:3]=np.round(tan*127); v['t'][:,3]=np.where(sign<0,-127,127); v['uv']=np.stack([uv[:,0],1-uv[:,1]],1).round(6)
    if uv2 is not None: v['uv2']=np.clip(np.round(np.stack([uv2[:,0],1-uv2[:,1]],1)*65535),0,65535)
    if light is not None: v['l'][:,:light.shape[1]]=light
    if light is None or light.shape[1]<4: v['l'][:,3]=1
    raw=v.view(np.dtype((np.void,44))).ravel(); u,ix,inv=np.unique(raw,return_index=True,return_inverse=True)
    idx=inv.ravel()[tris.ravel()].astype('<u4').reshape(-1,3); idx=idx[(idx[:,0]!=idx[:,1])&(idx[:,1]!=idx[:,2])&(idx[:,0]!=idx[:,2])]
    # first-use order for vertex locality
    f=idx.ravel(); _,first=np.unique(f,return_index=True); order=f[np.sort(first)]; rm=np.empty(len(u),np.uint32); rm[order]=np.arange(len(order)); 
    with open(path,'wb') as o: o.write(b'VMSH'+struct.pack('<3I',len(order),idx.size,44)); o.write(v[ix][order].tobytes()); o.write(rm[idx].astype('<u4').tobytes())
    print(f'{os.path.basename(path)}: {len(order)} verts {len(idx)} tris')
def tris(me,sel=None):
    me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('loops',t); t=t.reshape(-1,3)
    if sel is not None: p=np.empty(len(me.loop_triangles),np.int32); me.loop_triangles.foreach_get('polygon_index',p); t=t[sel[p]]
    return t
def compact(t): u,i=np.unique(t.ravel(),return_inverse=True); return u,i.reshape(-1,3)
def unwrap(me,SZ,pad=1.5,gap=3,layer='LM'):
    """dominant-axis charts + shelf packing into a square atlas; returns per-loop uv (also stored as layer)"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    P=polys(me); npo=len(P['ls']); pol=np.repeat(np.arange(npo),P['lt']); ax=np.abs(P['n']).argmax(1); key=ax*2+(P['n'][np.arange(npo),ax]>0)
    o=np.argsort(P['le'],kind='stable'); e=P['le'][o]; p=pol[o]; j=np.nonzero(e[1:]==e[:-1])[0]; a,b=p[j],p[j+1]; k=key[a]==key[b]
    nc,ch=connected_components(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(npo,npo)),directed=False)
    co=P['co'][P['lv']]; la=ax[pol]; lc=ch[pol]; pr=np.where((la==0)[:,None],co[:,[1,2]],np.where((la==1)[:,None],co[:,[0,2]],co[:,[0,1]]))
    lo=np.full((nc,2),1e9); hi=np.full((nc,2),-1e9); np.minimum.at(lo,lc,pr); np.maximum.at(hi,lc,pr); ext=hi-lo; rot=ext[:,1]>ext[:,0]; w=np.where(rot,ext[:,1],ext[:,0]); h=np.where(rot,ext[:,0],ext[:,1])
    def packit(d):
        W=np.minimum(np.ceil(w*d),SZ-gap-1).astype(int)+gap; H=np.ceil(h*d).astype(int)+gap; X=np.zeros(nc,int); Y=np.zeros(nc,int); x=y=rh=0
        for i in np.lexsort((-W,-H)):
            if x+W[i]>SZ: y+=rh; x=0; rh=0
            if rh==0: rh=H[i]
            X[i]=x; Y[i]=y; x+=W[i]
            if y+H[i]>SZ: return None
        return X,Y
    A,Bd=.01,SZ/max(ext.max(),1e-3)*4
    for _ in range(18):
        mid=(A+Bd)/2
        if packit(mid): A=mid
        else: Bd=mid
    X,Y=packit(A); q=pr-lo[lc]; q=np.where(rot[lc][:,None],q[:,::-1],q); sc=np.minimum(A,(SZ-gap-1)/np.maximum(w,1e-6))[lc]
    uv=(np.stack([X[lc]+pad+q[:,0]*sc,Y[lc]+pad+q[:,1]*A],1)/SZ).astype(np.float32); L=me.uv_layers.get(layer) or me.uv_layers.new(name=layer); L.data.foreach_set('uv',uv.ravel()); me.uv_layers.active=L; print(f'{nc} charts, {A:.0f} texels/m'); return uv
