"""bake.npz -> lightmap.tex, probe volume, arena_*.mesh. argv: bake.npz outdir"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,bc; from export import write_mesh,boxuv,compact
D=np.load(sys.argv[1]); OD=sys.argv[2]; [os.makedirs(OD+d,exist_ok=True) for d in('/textures','/meshes')]
SCALE=dict(a_floor=.28,a_tread=.9,a_stone=.33,a_brick=.42,a_trim=.55,a_trimd=.7,a_rust=.5,a_black=1.)
def denoise(a):
    import oidn
    a=np.ascontiguousarray(np.minimum(a,40),dtype=np.float32); out=np.zeros_like(a); d=oidn.NewDevice(); oidn.CommitDevice(d); f=oidn.NewFilter(d,'RT'); oidn.SetSharedFilterImage(f,'color',a,oidn.FORMAT_FLOAT3,a.shape[1],a.shape[0]); oidn.SetSharedFilterImage(f,'output',out,oidn.FORMAT_FLOAT3,a.shape[1],a.shape[0])
    import ctypes,glob; lib=ctypes.CDLL(glob.glob(oidn.__path__[0]+'/lib*/libOpenImageDenoise.so*')[0]); lib.oidnSetFilter1b.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_bool]; lib.oidnSetFilter1b(f,b'hdr',True)
    oidn.CommitFilter(f); oidn.ExecuteFilter(f); print('oidn',oidn.GetDeviceError(d)); return out
lm=D['lm'].astype(np.float32); cover=lm.sum(2)>0; C='out/dn.npy'; dn=np.load(C) if os.path.exists(C) and os.path.getmtime(C)>os.path.getmtime(sys.argv[1]) else denoise(lm); np.save(C,dn)
for _ in range(3):   # push light into empty gutter texels so bilinear/mips never pick up black
    e=~cover; s=np.zeros_like(dn); n=np.zeros(e.shape,np.float32)
    for dy,dx in((0,1),(0,-1),(1,0),(-1,0)): c=np.roll(cover,(dy,dx),(0,1)); s+=np.roll(dn,(dy,dx),(0,1))*c[...,None]; n+=c
    f=e&(n>0); dn[f]=s[f]/n[f][:,None]; cover|=f
bc.write(OD+'/textures/lightmap.tex','bc6h',[[x] for x in [np.maximum(dn,0)[::-1]]])
from PIL import Image; k=max(1,lm.shape[0]//1024); Image.fromarray((np.clip(dn[::-1][::k,::k]*2,0,1)**(1/2.2)*255).astype('u1')).save('out/lm.png')
# probe volume: ambient cube -> L0 + L1 per colour, dark (buried) probes filled from neighbours
p=D['probe'].astype(np.float32); ok=p.sum((3,4))>.02*6; q=p.copy()
while not ok.all():
    s=np.zeros_like(q); n=np.zeros(ok.shape,np.float32)
    for ax in(0,1,2):
        for d in(1,-1):
            c=np.roll(ok,d,ax); v=np.roll(q,d,ax); i=[slice(None)]*3; i[ax]=0 if d==1 else -1; c[tuple(i)]=False; s+=v*c[...,None,None]; n+=c
    f=(~ok)&(n>0)
    if not f.any(): break
    q[f]=s[f]/n[f][:,None,None]; ok|=f
L0=q.mean(3); L1=np.stack([(q[:,:,:,0]-q[:,:,:,1])/2,(q[:,:,:,2]-q[:,:,:,3])/2,(q[:,:,:,4]-q[:,:,:,5])/2],3)  # y,z,x,axis,rgb
for ci,cn in enumerate('rgb'): v=np.concatenate([L1[...,ci],L0[...,ci:ci+1]],-1); bc.write(f'{OD}/textures/probe_{cn}.tex','rgba16f',[[v[:,z] for z in range(v.shape[1])]],layers=v.shape[1])   # slice=z, row=y, col=x
# meshes
def smooth(pos,cn,c):
    """average the per-corner light of corners sharing position + normal (removes bake noise, lets vertices weld)"""
    k=np.concatenate([np.round(pos*500),np.round(cn*4)],1).astype(np.int32); _,inv=np.unique(k,axis=0,return_inverse=True); inv=inv.ravel(); w=(c.sum(1)>1e-4)+1e-3; n=inv.max()+1; d=np.bincount(inv,w,n); return np.stack([np.bincount(inv,c[:,i]*w,n)/d for i in range(3)],1)[inv].astype(np.float32)
for tag in 'LV':
    pos,cn,pn,tri,mat,names=[D[tag+k] for k in('pos','cn','pn','tri','mat','names')]; uvn,T,S=None,None,None
    if tag=='V':   # corners embedded in neighbouring geometry bake black: borrow the polygon's lit corners
        c=D['Vcol']; pol=D['Vpol']; lit=c.sum(1)>1e-4; n=pol.max()+1; s=np.stack([np.bincount(pol,c[:,i]*lit,n) for i in range(3)],1); k=np.bincount(pol,lit,n); av=s/np.maximum(k,1)[:,None]; c=np.where(lit[:,None],c,av[pol]); m=np.bincount(pol,c.max(1),n)
        c=smooth(pos,cn,np.minimum(c,np.maximum(av[pol]*4,.02)))
    for i,nm in enumerate(names):
        sc=SCALE[nm]; sel=(mat==i)&(np.abs(pos[tri[:,0]][:,:2]).max(1)<30); u,t=compact(tri[sel]); uv,T,S=boxuv(pos[u],pn[u],sc); wear=1-np.abs(pn[u]).max(1); wear=np.clip((wear-.12)/.1,0,1)*(np.abs(pn[u]).max(1)<.75)
        write_mesh(f'{OD}/meshes/arena_{nm[2:]}.mesh',pos[u],cn[u],T,S,uv,uv2=D['Luv'][u] if tag=='L' else None,light=np.minimum(c[u],30) if tag=='V' else None,wear=wear,tris=t)
PC=smooth(D['Ppos'],D['Pcn'],D['Pcol'])
for i,nm in enumerate(D['Pnames']):
    s=dict(Barrel_01='barrels',military_crate_m_01='crates')[str(nm)]; u,t=compact(D['Ptri'][D['Pmat']==i]); write_mesh(f'{OD}/meshes/{s}.mesh',D['Ppos'][u],D['Pcn'][u],D['Ptan'][u],D['Psgn'][u],D['Puv'][u],light=PC[u],tris=t)
