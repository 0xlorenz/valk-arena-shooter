"""Four ray-marched smoke puffs in a 2x2 atlas -> smoke.tex. argv: outdir
R = light from above minus below, G = light from the right minus left (both around .5), B = mean light, A = opacity"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,bc
from concurrent.futures import ThreadPoolExecutor
N=256; D=128; OD=sys.argv[1]
ax=(np.arange(N)+.5)/N*2-1; az=(np.arange(D)+.5)/D*2-1
Y,X,Z=np.meshgrid(-ax.astype('f4'),ax.astype('f4'),az.astype('f4'),indexing='ij'); R=np.sqrt(X*X+Y*Y+Z*Z)
fy=np.fft.fftfreq(N)*N/2; fz=np.fft.rfftfreq(D)*D/2; F=np.sqrt(fy[:,None,None]**2+fy[None,:,None]**2+fz[None,None,:]**2).astype('f4'); F[0,0,0]=1
def field(r,lo,slope):
    y=np.fft.irfftn(np.fft.rfftn(r.standard_normal((N,N,D),dtype='f4'))*F**-slope*(F>=lo)*np.exp(-(F/26)**2),s=(N,N,D),axes=(0,1,2)).astype('f4'); return y/y.std()
def puff(k):
    r=np.random.default_rng(40+k); big=field(r,.9,2.9); mid=1-np.abs(field(r,2.,2.6))   # broad lobes + billows
    d=np.clip((.56+.085*big+.075*mid-R)/.20,0,1); d=d*d*(3-2*d)*np.clip((.97-R)/.2,0,1)*(.75+.25*np.clip(mid,-1,1)); s=d*(9./N*2)
    T=lambda a,ax_:np.exp(-1.15*(np.flip(np.cumsum(np.flip(a,ax_),ax_),ax_)-a*.5))
    up=np.exp(-1.15*(np.cumsum(s,0)-s*.5)); dn=T(s,0); lf=np.exp(-1.15*(np.cumsum(s,1)-s*.5)); rt=T(s,1); front=np.exp(-.7*np.cumsum(s*(N/D),2))
    o=s*(N/D)*.38; vis=np.exp(-(np.cumsum(o,2)-o)); w=vis*(1-np.exp(-o)); a=w.sum(2)
    q=lambda l:((w*l).sum(2)+.02*l.mean())/(a+.02)
    U,B,L_,Rr,Fr=map(q,(up,dn,lf,rt,front)); m=(U+B+L_+Rr+2*Fr)/6
    return np.stack([.5+.5*(U-B),.5+.5*(Rr-L_),m,a],-1)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as P: p=list(P.map(puff,range(4)))
    im=np.vstack([np.hstack(p[:2]),np.hstack(p[2:])]).clip(0,1); os.makedirs(OD+'/textures',exist_ok=True); bc.tex(f'{OD}/textures/smoke.tex','rgba8',im*255)
    if len(sys.argv)>2:
        from PIL import Image
        lit=(im[...,2]+(im[...,0]-.5)*.7)[...,None]; Image.fromarray(np.hstack([(im[...,i]*255).astype('u1') for i in(3,2,0)]+[((lit*im[...,3:]*.9+(1-im[...,3:])*.12)[...,0].clip(0,1)*255).astype('u1')])).save(sys.argv[2])
