"""Vectorised BC5 / BC6H (mode 11) / BC7 (mode 6) encoders and the .tex container (magic, SDL format, w, h, layers, levels, data)."""
import numpy as np,struct
W4=np.array([0,4,9,13,17,21,26,30,34,38,43,47,51,55,60,64])
FMT=dict(rgba8=4,bc5=17,bc7=18,bc6h=20,rgba16f=29)
def blocks(a):
    h,w,c=a.shape; ph,pw=(-h)%4,(-w)%4
    if ph or pw: a=np.pad(a,((0,ph),(0,pw),(0,0)),'edge'); h,w,c=a.shape
    return a.reshape(h//4,4,w//4,4,c).transpose(0,2,1,3,4).reshape(-1,16,c)
def pack(fields,n):
    lo=np.zeros(n,np.uint64); hi=np.zeros(n,np.uint64); pos=0
    for v,b in fields:
        v=np.broadcast_to(np.asarray(v),(n,)).astype(np.uint64)
        if pos<64:
            lo|=v<<np.uint64(pos)
            if pos+b>64: hi|=v>>np.uint64(64-pos)
        else: hi|=v<<np.uint64(pos-64)
        pos+=b
    assert pos==128,pos; return np.stack([lo,hi],1).tobytes()
def fit(B):
    m=B.mean(1,keepdims=True); D=B-m; ax=(D.max(1)-D.min(1))+1e-6
    C=np.einsum('nij,nik->njk',D,D)
    for _ in range(6): ax=np.einsum('njk,nk->nj',C,ax); ax/=np.linalg.norm(ax,axis=1,keepdims=True)+1e-9
    t=np.einsum('nij,nj->ni',D,ax); return m[:,0]+ax*t.min(1)[:,None],m[:,0]+ax*t.max(1)[:,None]
def lsq(B,idx,e0,e1):
    w=W4[idx]/64.; a=1-w; aa=(a*a).sum(1); bb=(w*w).sum(1); ab=(a*w).sum(1); d=aa*bb-ab*ab; ok=np.abs(d)>1e-3; d=np.where(ok,d,1)
    X=np.einsum('ni,nij->nj',a,B); Y=np.einsum('ni,nij->nj',w,B)
    return np.where(ok[:,None],(X*bb[:,None]-Y*ab[:,None])/d[:,None],e0),np.where(ok[:,None],(Y*aa[:,None]-X*ab[:,None])/d[:,None],e1)
def index(B,p0,p1):
    pal=(p0[:,None]*(64-W4)[None,:,None]+p1[:,None]*W4[None,:,None])/64.
    return np.argmin(((B[:,:,None]-pal[:,None])**2).sum(-1),-1)
def chunked(f,B,n=60000): return b''.join(f(B[i:i+n]) for i in range(0,len(B),n))
def bc7(a):
    if a.shape[2]==3: a=np.dstack([a,np.full(a.shape[:2],255,a.dtype)])
    def enc(B):
        B=B.astype(np.float32); e0,e1=fit(B); q=lambda e:np.clip(np.round((e-.5)/2),0,127).astype(int)
        p0=p1=1; idx=index(B,q(e0)*2.+1,q(e1)*2.+1); e0,e1=lsq(B,idx,e0,e1); a0,a1=q(e0),q(e1); idx=index(B,a0*2.+1,a1*2.+1)
        s=idx[:,0]>=8; a0,a1=np.where(s[:,None],a1,a0),np.where(s[:,None],a0,a1); idx=np.where(s[:,None],15-idx,idx)
        F=[(64,7)]+[x for c in range(4) for x in((a0[:,c],7),(a1[:,c],7))]+[(1,1),(1,1),(idx[:,0],3)]+[(idx[:,i],4) for i in range(1,16)]
        return pack(F,len(B))
    return chunked(enc,blocks(a))
def bc6h(a):
    h=np.clip(np.nan_to_num(a[...,:3]),0,60000).astype(np.float16).view(np.uint16).astype(np.float32)*64/31
    def enc(B):
        e0,e1=fit(B); q=lambda e:np.clip(np.round(e/64-.5),0,1023).astype(int); u=lambda x:np.where(x==0,0,np.where(x==1023,65535,x*64+32)).astype(np.float32)
        idx=index(B,u(q(e0)),u(q(e1))); e0,e1=lsq(B,idx,e0,e1); a0,a1=q(e0),q(e1); idx=index(B,u(a0),u(a1))
        s=idx[:,0]>=8; a0,a1=np.where(s[:,None],a1,a0),np.where(s[:,None],a0,a1); idx=np.where(s[:,None],15-idx,idx)
        return pack([(3,5)]+[(a0[:,c],10) for c in range(3)]+[(a1[:,c],10) for c in range(3)]+[(idx[:,0],3)]+[(idx[:,i],4) for i in range(1,16)],len(B))
    return chunked(enc,blocks(h))
def bc4half(x):
    hi=x.max(1).astype(int); lo=x.min(1).astype(int); lo=np.where(hi==lo,np.maximum(lo-1,0),lo); hi=np.where(hi==lo,hi+1,hi)
    pal=np.stack([hi,lo]+[((7-i)*hi+i*lo)/7 for i in range(1,7)],1); idx=np.argmin(np.abs(x[:,:,None]-pal[:,None]),-1).astype(np.uint64)
    v=hi.astype(np.uint64)|(lo.astype(np.uint64)<<np.uint64(8))
    for i in range(16): v|=idx[:,i]<<np.uint64(16+3*i)
    return v
def bc5(a):
    return chunked(lambda B:np.stack([bc4half(B[...,0].astype(np.float32)),bc4half(B[...,1].astype(np.float32))],1).tobytes(),blocks(a))
def half(a): return a[:a.shape[0]//2*2,:a.shape[1]//2*2].reshape(a.shape[0]//2,2,a.shape[1]//2,2,-1).mean((1,3))
def mips(a,kind='lin',minsz=4):
    """kind: srgb (filter in linear light) | nrm (renormalise) | lin"""
    a=a.astype(np.float32); f=(a/255)**2.2 if kind=='srgb' else a/127.5-1 if kind=='nrm' else a; out=[a]
    while min(f.shape[:2])>minsz:
        f=half(f)
        if kind=='nrm': f=f/np.maximum(np.linalg.norm(f,axis=2,keepdims=True),1e-6)
        out.append(np.clip(f,0,1)**(1/2.2)*255 if kind=='srgb' else (f+1)*127.5 if kind=='nrm' else f)
    return out
def write(path,fmt,levels,layers=1):
    """levels: list over mips of list over layers of arrays"""
    enc=dict(bc7=lambda a:bc7(np.clip(a+.5,0,255).astype(np.uint8)),bc5=lambda a:bc5(np.clip(a+.5,0,255).astype(np.uint8)),bc6h=bc6h,rgba16f=lambda a:np.asarray(a).astype('<f2').tobytes(),rgba8=lambda a:np.clip(a+.5,0,255).astype(np.uint8).tobytes())[fmt]
    h,w=levels[0][0].shape[:2]
    with open(path,'wb') as f:
        f.write(b'VTEX'+struct.pack('<5I',FMT[fmt],w,h,layers,len(levels)))
        for lv in levels:
            for a in lv: f.write(enc(a))
def tex(path,fmt,a,kind='lin',mip=True): write(path,fmt,[[x] for x in(mips(a,kind) if mip else [a])])
if __name__=='__main__':
    import sys,io
    from PIL import Image
    ROOT=sys.argv[1]; a=np.asarray(Image.open(ROOT+'/ph/tex/castle_brick_broken_06/diff.jpg').convert('RGB'))[:512,:512]
    def dds(data,w,h,dxgi): return b'DDS '+struct.pack('<7I44x',124,0x81007,h,w,len(data),0,1)+struct.pack('<2I4s5I',32,4,b'DX10',0,0,0,0,0)+struct.pack('<5I',0x1000,0,0,0,0)+struct.pack('<5I',dxgi,3,0,1,0)+data
    P=lambda x,y:10*np.log10(255**2/np.mean((x.astype(float)-y.astype(float))**2))
    d=np.asarray(Image.open(io.BytesIO(dds(bc7(a),512,512,98))).convert('RGB')); print('bc7 PSNR',P(a,d))
    n=np.asarray(Image.open(ROOT+'/ph/tex/castle_brick_broken_06/nor.jpg').convert('RGB'))[:512,:512]
    d=np.asarray(Image.open(io.BytesIO(dds(bc5(n),512,512,83))).convert('RGB')); print('bc5 PSNR',P(n[...,:2],d[...,:2]))
    f=(a/255.)**2.2; d=np.asarray(Image.open(io.BytesIO(dds(bc6h(f),512,512,95))).convert('RGB')); print('bc6h PSNR',P(np.clip(f*255,0,255),d))
