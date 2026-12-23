import numpy as np,sys,glob,wave,os
from scipy import signal as S
from PIL import Image,ImageDraw
d=sys.argv[1]; F=sorted(glob.glob(d+'/*.wav')); tiles=[]
print(f"{'name':18}{'ch':>3}{'sec':>6}{'peak':>6}{'rms50':>7}{'atk ms':>7}{'DC':>8}{'<120Hz':>7}{'120-2k':>7}{'2k+':>6}{'seam':>6}")
for p in F:
    w=wave.open(p); c=w.getnchannels(); a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,c)/32768.; m=a.mean(1); n=os.path.basename(p)[:-4]
    e=np.sqrt(S.fftconvolve(m**2,np.ones(2400)/2400)[:len(m)].clip(0)); pk=np.abs(a).max(); at=np.argmax(np.abs(m)>.5*np.abs(m).max())/48
    f,P=S.welch(m,48000,nperseg=4096); T=P.sum(); b=[P[(f>=x)&(f<y)].sum()/T for x,y in((0,120),(120,2000),(2000,24000))]
    seam=abs(m[0]-m[-1])/(np.abs(np.diff(m)).max()+1e-9) if 'loop' in n else 0
    print(f"{n:18}{c:3}{len(m)/48000:6.2f}{pk:6.2f}{e.max():7.3f}{at:7.1f}{m.mean():8.4f}{b[0]:7.2f}{b[1]:7.2f}{b[2]:6.2f}{seam:6.2f}")
    if n.endswith('_0'):
        f,t,Z=S.spectrogram(m[:48000*3],48000,nperseg=1024,noverlap=768); fi=np.geomspace(40,20000,150); L=10*np.log10(Z+1e-12); k=np.array([L[np.argmin(abs(f-x))] for x in fi])[::-1]; k=np.clip((k-k.max()+75)/75,0,1)
        im=Image.fromarray((np.stack([k**1.2,k**2.2,np.clip(1.6*k-k**2*1.1,0,1)],-1)*255).astype('u1')).resize((300,150)); g=ImageDraw.Draw(im); g.text((4,3),f'{n[:-2]} {len(m)/48000:.2f}s',fill='white')
        y=m[:48000*3]; q=np.array_split(y,300); [g.line([(i,150-14-int(s.max()*13)),(i,150-14-int(s.min()*13))],fill=(120,255,160)) for i,s in enumerate(q)]; tiles.append(im)
W=Image.new('RGB',(6*306,((len(tiles)+5)//6)*156))
for i,t in enumerate(tiles): W.paste(t,(i%6*306,i//6*156))
W.save('out/snd.png')
