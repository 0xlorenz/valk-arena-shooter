"""emissive geometry -> emissive.mesh (vertex light = radiance, w = kind 0 solid,1 window,2 hologram), plasma.mesh, field.mesh, sky panorama. argv: outdir"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *; from export import *; import arena
OD=sys.argv[1]; os.makedirs(OD+'/meshes',exist_ok=True); reset(); LOD.update(minbev=.0125,seg=1)
EM=dict(a_cyan=((.10,.60,1),16,0),a_cyanh=((.35,.78,1),55,0),a_amber=((1,.42,.10),14,0),a_neonr=((1,.05,.04),14,0),a_neonb=((.12,.35,1),18,0),a_green=((.10,.9,.45),6,0),a_white=((.75,.88,1),18,0),a_win=((.25,.62,.72),1.5,1),a_winw=((1,.55,.22),2.2,1),a_holo=((1,.10,.05),5,2),a_field=((.08,.42,1),3.2,0))
def dump(name,want):
    o=join(realize([x for x in bpy.context.scene.objects if x.type in('MESH','CURVE','FONT') and x.active_material and x.active_material.name.split('.')[0] in want])); me=o.data; P=polys(me); pol=np.repeat(np.arange(len(P['ls'])),P['lt']); mi=P['mi'][pol]; names=[x.name.split('.')[0] for x in me.materials]
    L=np.zeros((len(pol),4),np.float32)
    for i,n in enumerate(names): c,s,k=EM[n]; L[mi==i]=[c[0]*s,c[1]*s,c[2]*s,k]
    pos=P['co'][P['lv']]; pn=P['n'][pol]; u,t=compact(tris(me)); uv,T,S=boxuv(pos[u],pn[u],1.); write_mesh(f'{OD}/meshes/{name}.mesh',pos[u],corner_normals(me)[u],T,S,uv,light=L[u],tris=t); bpy.data.objects.remove(o)
pl,rg=arena.plasma,arena.rings; arena.plasma=arena.rings=lambda *a,**k:None
m=arena.build(live=True,cityon=False,props=False); dump('emissive',[k for k in EM if k!='a_field'])

def shafts():
    q,L,U,T_=[],[],[],[]
    for p,t,W_,c,a in arena.SPOTS:
        p,t=V(G(*p)),V(G(*t)); d=(t-p); H=d.length*.97; d.normalize(); x=d.cross(V((0,1,0))).normalized(); y=d.cross(x); r=H*math.tan(math.radians(a/2))*.85; N=40; k=W_/2600*.42
        for i in range(N):
            f=lambda j,z:(p+d*(H*z)+(x*math.cos(math.tau*j/N)+y*math.sin(math.tau*j/N))*(.12+r*z),(x*math.cos(math.tau*j/N)+y*math.sin(math.tau*j/N)),z)
            s=len(q); Q=[f(i,0),f(i+1,0),f(i+1,1),f(i,1)]; q+=[list(v[0]) for v in Q]; U+=[(i/N,1-v[2]) for v in Q]; L+=[(c[0]*k,c[1]*k,c[2]*k,1) for v in Q]; T_+=[list(v[1]) for v in Q]
    n=len(q); tr=np.arange(n).reshape(-1,4)[:,[0,1,2,0,2,3]].reshape(-1,3); nr=np.array(T_,np.float32); write_mesh(f'{OD}/meshes/shafts.mesh',np.array(q,np.float32),nr,np.roll(nr,1,1),np.ones(n),np.array(U,np.float32),light=np.array(L,np.float32),tris=tr)
shafts(); b=arena.A('pl'); pl(b,m); b.done(); dump('plasma',['a_cyanh']); dump('field',['a_field'])

def padglow(N=48,H=.85):
    """low energy skirt on each jump pad: w = 2, uv.y = 0 at the pad, 1 where it has faded out"""
    q,U,T_=[],[],[]
    for sx in(-1,1):
        for sz in(-1,1):
            for i in range(N):
                for j,h in((i,0),(i+1,0),(i+1,1),(i,1)): a=math.tau*j/N; r=.90+.10*h; q.append(G(sx*5.4+r*math.cos(a),.2+H*h,sz*10.8+r*math.sin(a))[:]); U.append((j/N,1-h)); T_.append(G(math.cos(a),0,math.sin(a))[:])
    n=len(q); tr=np.arange(n).reshape(-1,4)[:,[0,1,2,0,2,3]].reshape(-1,3); nr=np.array(T_,np.float32); write_mesh(f'{OD}/meshes/padglow.mesh',np.array(q,np.float32),nr,np.roll(nr,1,1),np.ones(n),np.array(U,np.float32),light=np.tile(np.array([.26,1.35,3.2,2],np.float32),(n,1)),tris=tr)
padglow()
