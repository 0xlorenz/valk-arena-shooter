#!/usr/bin/env python3
"""Builds every DM-Aether sound effect by layering CC0 field recordings (see ../recordings.txt), 48 kHz 16-bit stereo WAV.
usage: sfx.py RECDIR OUTDIR     RECDIR/<id>.wav = 48 kHz stereo float WAVs made by ../fetch_recordings.py"""
import numpy as np,sys,os,struct,wave
from fractions import Fraction
from functools import lru_cache
from scipy import signal as S
SR=48000; REC,OUT=sys.argv[1:3]
@lru_cache(None)
def rec(i):
    b=open(f'{REC}/{i}.wav','rb').read(); p=12
    while True:
        k,n=b[p:p+4],struct.unpack('<I',b[p+4:p+8])[0]
        if k==b'data': n=min(n,len(b)-p-8)//8*8; return np.frombuffer(b[p+8:p+8+n],'<f4').reshape(-1,2).T.astype(float)
        p+=8+n+(n&1)
def filt(x,kind,f,o=2): return S.sosfilt(S.butter(o,np.clip(f,15,SR*.47),kind,fs=SR,output='sos'),x)
def lp(x,f,o=2): return filt(x,'low',f,o)
def hp(x,f,o=2): return filt(x,'high',f,o)
def pitch(x,semi):
    """tape-style: slower = lower, heavier"""
    if not semi: return x
    r=Fraction(2**(-semi/12)).limit_denominator(60); return S.resample_poly(x,r.numerator,r.denominator,axis=-1)
def cut(i,t,dur,semi=0,lo=None,hi=None,gain=1.,dec=None,att=0.,snap=True,fade=.06,at=0.,rev=False):
    """a piece of recording `i` near second `t`, aligned to its first transient, shaped and normalised, placed at `at` seconds"""
    x=rec(i); a=int(t*SR); n=int(dur*SR*2**(semi/12)*1.01)+99
    if snap: w=np.abs(x[:,a:a+int(.45*SR)]).max(0); a+=max(int(np.argmax(w>.30*w.max()))-60,0)
    y=pitch(x[:,a:a+n].copy(),semi)[:,:int(dur*SR)]
    if rev: y=y[:,::-1]
    if hi: y=lp(y,hi)
    if lo: y=hp(y,lo)
    t_=np.arange(y.shape[1])/SR
    if dec: y=y*np.exp(-np.maximum(t_-att,0)/dec)
    if att: y=y*np.minimum(t_/att,1)**1.5
    k=min(int(fade*SR),y.shape[1]); y[:,-k:]*=np.cos(np.linspace(0,np.pi/2,k))**2; y[:,:24]*=np.linspace(0,1,24)
    e=np.sqrt(S.fftconvolve((y**2).mean(0),np.ones(1200)/1200)[:y.shape[1]].clip(0)).max()   # loudest 25 ms
    return y/max(e,1e-9)*gain*.25,at
def mix(*L):
    n=max(y.shape[1]+int(a*SR) for y,a in L); o=np.zeros((2,n))
    for y,a in L: k=int(a*SR); o[:,k:k+y.shape[1]]+=y
    return o
def compress(x,thr=.22,ratio=3.,att=.004,rel=.09):
    """bus compressor: keeps the first crack, then lifts body and tail"""
    e=np.sqrt(S.fftconvolve((x**2).mean(0),np.ones(480)/480)[:x.shape[1]].clip(1e-12)); g=np.minimum((e/thr)**(1/ratio-1),1); y=np.empty_like(g); s=1.; ka,kr=np.exp(-32/(att*SR)),np.exp(-32/(rel*SR))
    for i in range(0,len(g),32): v=g[i]; s=v+(s-v)*(ka if v<s else kr); y[i:i+32]=s
    return x*np.interp(np.arange(len(y)),np.arange(0,len(y),32)+16,y[::32])
def hall(seed=1,rt=1.5):
    r=np.random.default_rng(seed); t=np.arange(int(rt*SR))/SR; x=r.standard_normal((2,len(t))); y=lp(x,4200)*np.exp(-6.9*t/rt)+.8*lp(x,700)*np.exp(-5.2*t/rt); y=hp(y,110)*(1-np.exp(-t/.02)); return y/np.sqrt((y**2).sum(1,keepdims=True))
IR=hall()
def master(x,peak=.92,drive=1.6,wet=.10,comp=True,top=None,low=0.):
    if wet: w=np.array([S.fftconvolve(c,h) for c,h in zip(x,IR)]); w[:,:x.shape[1]]+=x/wet; x=w*wet
    if low: x=x+low*lp(x,110)
    x=hp(x,28); x=lp(x,top) if top else x; x=x/np.abs(x).max(); x=compress(x) if comp else x; x=x/np.abs(x).max(); x=np.tanh(x*drive)/np.tanh(drive)
    m=np.abs(x).max(0); m/=m.max(); n=np.nonzero(m>.004)[0][-1]; x=x[:,:n]; k=min(int(.08*SR),n//3); x[:,-k:]*=np.linspace(1,0,k)**1.5; return x/np.abs(x).max()*peak
def loop(i,t,dur,semi=0,lo=None,hi=None,gain=1.,x=1.):
    """seamless loop with an equal-power crossfade of `x` seconds"""
    y,_=cut(i,t,dur+x,semi,lo,hi,1.,snap=False,fade=.001); n,k=int(dur*SR),int(x*SR); y=y[:,:n+k]; y=y-y.mean(1,keepdims=True); f=np.linspace(0,np.pi/2,k); o=y[:,:n].copy(); o[:,:k]=o[:,:k]*np.sin(f)+y[:,n:n+k]*np.cos(f); return o/np.sqrt((o**2).mean())*gain
def looped(*L,peak=.6,drive=1.2): x=sum(L); x=x/np.abs(x).max(); x=np.tanh(x*drive); return x/np.abs(x).max()*peak
# ------------------------------------------------------------------ weapons
def shock_fire(v):     # dense plasma blast, no gunshot underneath; levelled by its loudest 100 ms above 150 Hz
    x=master(mix(cut('160880',0,1.,-2-v*.4,hi=4500,dec=.22)),drive=1.3,wet=.04); y=hp(x,150); return x*min(.21/np.sqrt(S.fftconvolve((y**2).mean(0),np.ones(4800)/4800).clip(0)).max(),.92/np.abs(x).max())
def shock_orb(v):      # heavy launcher, dark swell leaving the barrel
    return master(mix(cut('807664',(0,.97)[v],.95,-5,hi=2600,dec=.30),cut('187542',(0,1.95)[v],.6,-4,hi=1200,gain=1.0,dec=.16),cut('523978',.5,1.1,-3,hi=1500,gain=.7,dec=.35,att=.05,snap=False),cut('210878',(3.,1.6)[v],.9,-7,hi=2600,gain=.6,dec=.28,att=.02)),drive=1.8,low=.3)
def shock_combo(v):    # close explosion with a lightning strike inside it
    return master(mix(cut('523978',.4,.13,0,hi=2500,gain=.5,att=.12,snap=False,fade=.01),cut('251759',0,2.6,-3-v,dec=.9,at=.11),cut('437243',20.3,3.2,-2,hi=9000,gain=.8,dec=.8,at=.115),cut('264031',0,2.8,-3,gain=1.0,dec=1.,at=.11),cut('210878',(.8,2.6)[v],1.6,-5,lo=100,hi=4500,gain=.5,dec=.4,at=.14),cut('398274',.3,1.8,-5,hi=5000,gain=.22,dec=.5,snap=False,at=.16)),drive=2.2,wet=.14)
def rocket_fire(v):    # recoilless launcher + motor igniting
    return master(mix(cut('249298',(0,3.6,7.5)[v],1.6,-2,hi=8000,dec=.45),cut('187542',(0,1.95,0)[v],.7,-5,hi=700,gain=1.1,dec=.16),cut('494827',(.3,1.7,3.)[v],1.5,-1,hi=5000,gain=.5,dec=.4,att=.05,snap=False,at=.03)),drive=1.8,low=.2)
def explosion(v):
    a=(('609587',0,-2),('251759',0,-2),('563010',.6,-3))[v]
    return master(mix(cut(a[0],a[1],3.,a[2],dec=.9),cut('264031',0,3.,-3-v*.5,gain=1.0,dec=.9),cut('239135',(0,3.3,8.3)[v],.5,-3,hi=900,gain=.8,dec=.15),cut('132929',2.2+v*.9,2.2,-2,lo=150,hi=7000,gain=.30,att=.25,dec=1.,snap=False,at=.35)),drive=2.4,wet=.12,low=.5)
def flak_fire(v):      # 12-gauge pitched down over a cannon, then the action cycling
    return master(mix(cut('Mossberg_N_26P',(.6,4.3,7.7)[v],1.0,-5,hi=8500,gain=1.0,dec=.22),cut('Nova_O_17P',(.5,3.5,.5)[v],.5,-3,lo=120,hi=7000,gain=.7,dec=.09),cut('187767',(0,6.2,0)[v],1.4,-3-v*.3,hi=2200,gain=1.15,dec=.28),cut('239135',(3.3,0,8.3)[v],.5,-4,hi=500,gain=.9,dec=.14),
        cut('370344',(1.35,3.2,5.1)[v],.42,-7,lo=90,hi=3000,gain=.17,at=.34)),drive=2.8,low=.35,wet=.09)
def flak_lob(v):       # hollow grenade-launcher thump
    return master(mix(cut('162402',0,.5,-6,hi=4000,gain=.9,dec=.16),cut('187542',(0,1.95)[v],1.,-4,hi=2600,gain=1.0,dec=.22),cut('187767',(0,6.2)[v],.9,-4,hi=800,gain=.9,dec=.2),cut('370344',(1.35,3.2)[v],.42,-7,lo=90,hi=3600,gain=.16,at=.42)),drive=1.8,low=.2)
def ricochet(v):
    a=(('148840',.38),('148840',.80),('148840',1.30),('505238',.5),('148827',.25),('148827',1.7))[v]; return master(mix(cut(a[0],a[1],.42,-5,lo=150,hi=5500,dec=.11),cut('179341',(.3,2.2)[v%2],.2,-4,hi=2500,gain=.7,dec=.05)),peak=.8,drive=1.4,wet=.08)
def spark_hit(v):      # beam slapping stone
    return master(mix(cut('179341',(.3,2.2,11.3)[v],.5,-5,hi=4500,gain=1.,dec=.12),cut('640204',.1,.35,-3,hi=500,gain=.8,dec=.09),cut('210878',(1.1,2.5,4.2)[v],.4,-3,lo=150,hi=5000,gain=.7,dec=.09),cut('396470',(1.,3.,5.)[v],.5,-7,lo=200,hi=6000,gain=.35,dec=.14,snap=False)),peak=.85,drive=1.6)
def hit(v):            # dull knock of a round on armour plate
    return master(mix(cut('244983',0,.14,(-1,0,1)[v],lo=140,hi=2600,gain=1.,dec=.035),cut('179341',(.3,2.2,11.3)[v],.12,-2,hi=3000,gain=.6,dec=.03)),peak=.75,drive=1.3,wet=.03)
def kill(v):     # small, low: muffled burst, plate buckling, power dying
    return master(mix(cut('264031',0,.9,-1-v,hi=420,gain=1.,dec=.18),cut('703247',.02,.9,-5-v,hi=1500,gain=.7,dec=.17),cut('844244',.5,1.0,-3,hi=700,gain=.35,dec=.30,snap=False,at=.03)),peak=.85,drive=1.4,wet=.08)
def hurt(v):           # a bolt landing on your own armour: close, blunt, a little arcing
    return master(mix(cut('640204',.1,.35,-4-v*.6,hi=700,gain=1.,dec=.08),cut('707667',(1.,6.,13.)[v],.25,-7,lo=120,hi=1800,gain=.35,dec=.07,snap=False),cut('210878',(1.1,2.5,4.2)[v],.3,-6,lo=80,hi=2200,gain=.45,dec=.08)),peak=.80,drive=1.6,wet=.03)
def death(v):          # armour hitting the floor while its power fails
    return master(mix(cut('264031',0,1.,-3,hi=400,gain=.9,dec=.20),cut('844244',.3,1.4,-4,hi=900,gain=.6,dec=.45,snap=False),cut('640204',.1,.5,-5,hi=500,gain=1.,dec=.12,at=.42),cut('707667',6.,.5,-8,lo=100,hi=1600,gain=.35,dec=.12,snap=False,at=.43)),peak=.85,drive=1.5,wet=.08)
# ------------------------------------------------------------------ movement
def jumppad(v): return master(mix(cut('118934',.5,1.3,-2,hi=900,gain=1.,dec=.28),cut('558827',.30,.9,-3,hi=2600,gain=.9,dec=.3,att=.05,snap=False),cut('131302',.35,.5,-6,hi=3000,gain=.35,dec=.18,snap=False)),drive=1.5)
def dodge(v): return master(mix(cut('558827',.42,.42,(0,-1.5)[v],lo=130,hi=2200,gain=1.,dec=.13,att=.03,snap=False),cut('521590',(.7,1.9)[v],.2,-4,hi=1600,gain=.7,dec=.06),cut('707667',(2.,9.)[v],.35,-6,lo=120,hi=2600,gain=.22,dec=.10,snap=False)),peak=.8,drive=1.3,wet=.05)
def jump(v): return master(mix(cut('521590',(1.25,2.4)[v],.22,-5,hi=1300,gain=1.,dec=.06),cut('558477',(.22,1.72)[v],.22,-5,lo=80,hi=1700,gain=.6,dec=.08,snap=False),cut('707667',(4.,11.)[v],.3,-7,lo=120,hi=2200,gain=.22,dec=.09,snap=False)),peak=.75,drive=1.2,wet=.04)
def land(v): return master(mix(cut('558477',(.42,1.92)[v],.45,-6,hi=2200,gain=1.,dec=.10),cut('640204',.1,.4,-4,hi=260,gain=1.1,dec=.09),cut('707667',(6.,13.)[v],.4,-7,lo=120,hi=2200,gain=.25,dec=.11,snap=False,at=.015)),peak=.85,drive=1.5,wet=.05)
def step(v):
    t=(.12,.72,1.28,1.85,2.42,3.05,.72,1.85)[v]; return master(mix(cut('521590',t,.28,(-4,-4.5,-3.5,-4,-5,-4.2,-6,-5.5)[v],lo=55,hi=2600,gain=1.,dec=.07),cut('707667',1.+v*2.1,.22,-7,lo=150,hi=2000,gain=.13,dec=.07,snap=False)),peak=.75,drive=1.2,wet=.05)
def switch(v): return master(mix(cut('370344',(1.35,2.4,4.)[v],.40,-8,lo=80,hi=2000,gain=1.),cut('784753',0,.3,-10,hi=1600,gain=.5,at=.02),cut('640204',.1,.3,-1,hi=420,gain=.55,dec=.05,at=.17),cut('707667',3.+v*3,.4,-6,lo=120,hi=2400,gain=.25,dec=.14,snap=False)),peak=.75,drive=1.3,wet=.04)
def respawn(v): return master(mix(cut('844244',.1,1.1,-1,lo=90,hi=1800,gain=1.,rev=True,snap=False),cut('210878',2.,1.1,-8,hi=1600,gain=.4,att=.9,snap=False),cut('640204',.1,.4,-3,hi=500,gain=.9,dec=.10,at=1.0)),peak=.75,drive=1.3)
# ------------------------------------------------------------------ loops
def ambience_loop(v): return looped(loop('637513',23,20,-2,lo=35,hi=3500,gain=1.,x=3),loop('883872',3,20,-1,hi=600,gain=.6,x=3),peak=.55,drive=1.)
def reactor_loop(v): return looped(loop('328223',4,8,-5,hi=1800,gain=1.),loop('883872',8,8,-5,hi=300,gain=.5),peak=.6)
def rocket_loop(v): return looped(loop('494827',.3,3.,-2,hi=5500,gain=1.,x=.6),peak=.75,drive=1.6)
def orb_loop(v): return looped(loop('210878',1.2,2.,-7,lo=50,hi=2400,gain=1.,x=.5),loop('328223',9,2.,-3,hi=900,gain=.7,x=.5),peak=.65,drive=1.4)
ALL=[(shock_fire,3),(shock_orb,2),(shock_combo,2),(rocket_fire,3),(explosion,3),(flak_fire,3),(flak_lob,2),(ricochet,6),(spark_hit,3),(hit,3),(kill,2),(jumppad,1),(dodge,2),(jump,2),(land,2),(step,8),(switch,3),(respawn,1),(hurt,3),(death,1),(ambience_loop,1),(reactor_loop,1),(rocket_loop,1),(orb_loop,1)]
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); n=0
    for f,k in ALL:
        for i in range(k):
            y=f(i); n+=1
            with wave.open(f'{OUT}/{f.__name__}_{i}.wav','wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y,-1,1).T*32767).round().astype('<i2').tobytes())
    print(n,'files')
