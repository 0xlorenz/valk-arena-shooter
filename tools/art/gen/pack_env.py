"""pano.exr -> env.tex (GGX-prefiltered BC6H cube, 7 mips); sky.exr -> sky.tex. argv: env|sky outdir"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,bc; from prev import load; H=os.path.dirname(os.path.abspath(__file__)); OD=sys.argv[2]
if sys.argv[1]=='sky':
    a=load(H+'/out/sky.exr')[...,:3]; bc.write(OD+'/textures/sky.tex','bc6h',[[np.clip(a,0,60)]]); sys.exit()
P=np.clip(load(H+'/out/pano.exr')[...,:3],0,40).astype(np.float32); N=256; pyr=[P]
while pyr[-1].shape[0]>4: q=pyr[-1]; pyr.append((q[::2,::2]+q[1::2,::2]+q[::2,1::2]+q[1::2,1::2])/4)
def look(d,lod):
    q=pyr[min(int(round(lod)),len(pyr)-1)]; h,w,_=q.shape; u=(np.arctan2(d[...,0],-d[...,2])/(2*np.pi)+.5)*w-.5; v=(.5-np.arcsin(np.clip(d[...,1],-1,1))/np.pi)*h-.5
    x0=np.floor(u).astype(int); y0=np.floor(v).astype(int); fx=(u-x0)[...,None]; fy=(v-y0)[...,None]; g=lambda y,x:q[np.clip(y,0,h-1),x%w]; return (g(y0,x0)*(1-fx)+g(y0,x0+1)*fx)*(1-fy)+(g(y0+1,x0)*(1-fx)+g(y0+1,x0+1)*fx)*fy
def faces(n):
    s=(np.arange(n)+.5)/n*2-1; u,v=np.meshgrid(s,s); o=np.ones_like(u); F=[(o,-v,-u),(-o,-v,u),(u,o,v),(u,-o,-v),(u,-v,o),(-u,-v,-o)]; d=np.stack([np.stack(f,-1) for f in F]); return (d/np.linalg.norm(d,axis=-1,keepdims=True)).astype(np.float32)
levels=[]
for m in range(7):
    n=N>>m; d=faces(n); r=m/6
    if m==0: c=look(d,0)
    else:
        a=r*r; K=64; i=np.arange(K); x1=(i+.5)/K; x2=np.array([int(f'{k:06b}'[::-1],2)/64 for k in i]); ct=np.sqrt((1-x1)/(1+(a*a-1)*x1)); st=np.sqrt(1-ct*ct); up=np.where(np.abs(d[...,1:2])<.95,np.array([0,1,0],np.float32),np.array([1,0,0],np.float32)); t=np.cross(up,d); t/=np.linalg.norm(t,axis=-1,keepdims=True); b=np.cross(d,t); c=np.zeros_like(d); w=0
        for k in range(K):
            h=t*(st[k]*np.cos(2*np.pi*x2[k]))+b*(st[k]*np.sin(2*np.pi*x2[k]))+d*ct[k]; l=2*(d*h).sum(-1,keepdims=True)*h-d; nl=np.maximum((l*d).sum(-1,keepdims=True),0); D=a*a/(np.pi*((ct[k]**2)*(a*a-1)+1)**2); lod=max(0,.5*np.log2((1/(K*D/4+1e-6))/(4*np.pi/(P.shape[0]*P.shape[1])*1.5)+1e-9)); c+=look(l,lod)*nl; w=w+nl
        c/=np.maximum(w,1e-4)
    levels.append([np.clip(c[f],0,60).astype(np.float32) for f in range(6)])
bc.write(OD+'/textures/env.tex','bc6h',levels,layers=6)
