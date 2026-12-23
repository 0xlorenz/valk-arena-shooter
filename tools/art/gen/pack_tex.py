"""tiling materials, noise and HUD atlas. argv: outdir"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,bc; from PIL import Image,ImageDraw,ImageFont,ImageFilter; from concurrent.futures import ThreadPoolExecutor as X
OD=sys.argv[1]; R_=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PH=R_+'/ph'; os.makedirs(OD+'/textures',exist_ok=True)
rd=lambda p,m='RGB',s=2048:np.asarray(Image.open(p).convert(m).resize((s,s),Image.LANCZOS)).astype(np.float32)
def grade(c,sat,val,tint): c=(c/255)**2.2; hi=c.max(2,keepdims=True); c=(hi+(c-hi)*sat)*val*np.array(tint); return np.clip(c,0,1)
# name: source, saturation, value, tint, metallic, roughness range, size   (same grade as the concept renders)
M=dict(floor=('damaged_concrete_floor',.35,1.5,(.80,.88,1),0,(.25,.95),2048),tread=('metal_plate',.3,1.2,(.8,.88,1),.9,(.2,.7),1024),stone=('concrete_wall_008',.35,.55,(.85,.92,1),0,(.45,1),2048),brick=('castle_brick_broken_06',.55,.62,(.9,.88,.95),0,(.4,1),2048),trim=('metal_plate_02',.45,1.1,(.75,.82,.95),.9,(.25,.75),2048),trimd=('rust_coarse_01',.4,.5,(.8,.85,1),.85,(.3,.8),1024),rust=('rusty_metal_04',.7,.75,(1,1,1),.4,(.35,.9),1024))
def mat(n):
    s,sat,val,tint,met,rr,sz=M[n]; d=f'{PH}/tex/{s}/'; a=grade(rd(d+'diff.jpg',s=sz),sat,val,tint)**(1/2.2)*255; h=rd(d+'disp.jpg','L',sz); h=(h-h.min())/(np.ptp(h)+1e-6)*255
    bc.tex(f'{OD}/textures/{n}_albedo.tex','bc7',np.dstack([a,h]),'lin'); bc.tex(f'{OD}/textures/{n}_normal.tex','bc5',rd(d+'nor.jpg',s=sz),'nrm')
    r=rd(d+'rough.jpg','L',sz)/255; r=rr[0]+(rr[1]-rr[0])*(r*r*(3-2*r)); bc.tex(f'{OD}/textures/{n}_orm.tex','bc7',np.dstack([rd(d+'ao.jpg','L',sz),r*255,np.full_like(r,met*255)]))
def model(n,src,sat=1.,val=1.,sz=1024):
    d=f'{PH}/models/{src}/textures/'; f=os.listdir(d); g=lambda k:d+next(x for x in f if k in x); bc.tex(f'{OD}/textures/{n}_albedo.tex','bc7',grade(rd(g('_diff'),s=sz),sat,val,(1,1,1))**(1/2.2)*255,'srgb'); bc.tex(f'{OD}/textures/{n}_normal.tex','bc5',rd(g('_nor_gl'),s=sz),'nrm'); arm=next((x for x in f if '_arm' in x),None)
    if arm: a=rd(d+arm,s=sz)
    else: a=np.dstack([np.full((sz,sz),255.),rd(g('_rough'),'L',sz),rd(g('_metal'),'L',sz) if any('_metal' in x for x in f) else np.zeros((sz,sz))])
    bc.tex(f'{OD}/textures/{n}_orm.tex','bc7',a)
def noise(sz=512):
    """tileable fbm, 4 independent channels, flattened histogram"""
    r=np.random.default_rng(5); f=np.hypot(*np.meshgrid(np.fft.fftfreq(sz)*sz,np.fft.fftfreq(sz)*sz)); f[0,0]=1; out=[]
    for k in range(4): y=np.fft.ifft2(np.fft.fft2(r.standard_normal((sz,sz)))*f**-1.55*(f>=3)).real; s=np.argsort(np.argsort(y.ravel())).reshape(sz,sz)/(sz*sz); out.append(s*255)
    bc.tex(f'{OD}/textures/noise.tex','rgba8',np.dstack(out))
def hud():
    """1024 atlas: glyphs + icons + crosshairs; hud.fnt lists rects (x,y,w,h,advance,yoff) for ASCII 32..126 at 64 px then named sprites"""
    import struct; from scipy.ndimage import gaussian_filter
    A=Image.new('RGBA',(1024,1024),(255,255,255,0)); F=ImageFont.truetype(R_+'/fonts/Oxanium.ttf',56); F.set_variation_by_axes([700]); x=y=4; rec=[]; asc=F.getmetrics()[0]
    for c in range(32,127):
        b=F.getbbox(chr(c),anchor='ls'); w,h=max(b[2]-b[0],1)+8,max(b[3]-b[1],1)+8
        if x+w>1020: x=4; y+=66
        g=Image.new('L',(w,h)); ImageDraw.Draw(g).text((4-b[0],4-b[1]),chr(c),font=F,fill=255,anchor='ls'); A.paste(Image.merge('RGBA',[Image.new('L',(w,h),255)]*3+[g]),(x,y)); rec.append((x,y,w,h,round(F.getlength(chr(c))),b[1]-4,b[0]-4)); x+=w+2
    y+=70; SS=4
    def spr(w,h,fn):
        nonlocal x,y
        if x+w>1020: x=4; y+=spr.h+4; spr.h=0
        l=Image.new('L',(w*SS,h*SS)); fn(ImageDraw.Draw(l),SS,w,h); l=l.resize((w,h),Image.LANCZOS); A.paste(Image.merge('RGBA',[Image.new('L',(w,h),255)]*3+[l]),(x,y)); rec.append((x,y,w,h,0,0,0)); x+=w+4; spr.h=max(spr.h,h)
    spr.h=0; x=4; arc=lambda d,s,cx,cy,r,w,a,b:d.arc([(cx-r)*s,(cy-r)*s,(cx+r)*s,(cy+r)*s],a,b,fill=255,width=int(w*s)); q=lambda a:(np.cos(np.radians(a)),np.sin(np.radians(a)))
    spr(8,8,lambda d,s,w,h:d.rectangle([0,0,w*s,h*s],fill=255))                                                     # 0 solid
    def sr(d,s,w,h):
        c=w/2; arc(d,s,c,c,40,3.4,20,160); arc(d,s,c,c,40,3.4,200,340)
        for a in(0,90,180,270): u=q(a); d.line([((c+20*u[0])*s,(c+20*u[1])*s),((c+58*u[0])*s,(c+58*u[1])*s)],fill=255,width=int(3.4*s))
        d.ellipse([(c-4)*s,(c-4)*s,(c+4)*s,(c+4)*s],fill=255)
    def rl(d,s,w,h):
        c=w/2
        for i in range(3): u=q(-90+120*i); arc(d,s,c+26*u[0],c+26*u[1],21,3.2,0,360); arc(d,s,c,c,59,4,-60+120*i-28,-60+120*i+28)
        d.ellipse([(c-4)*s,(c-4)*s,(c+4)*s,(c+4)*s],fill=255)
    def fk(d,s,w,h):
        c=w/2
        for a in(45,135,225,315): u=q(a); arc(d,s,c,c,54,5,a-24,a+24); d.line([((c+36*u[0])*s,(c+36*u[1])*s),((c+48*u[0])*s,(c+48*u[1])*s)],fill=255,width=int(4.5*s))
        d.ellipse([(c-4)*s,(c-4)*s,(c+4)*s,(c+4)*s],fill=255)
    for f in(sr,rl,fk): spr(128,128,f)                                                                             # 1..3 crosshairs
    def hm(d,s,w,h):
        c=w/2
        for a in(45,135,225,315): u=q(a); d.line([((c+20*u[0])*s,(c+20*u[1])*s),((c+44*u[0])*s,(c+44*u[1])*s)],fill=255,width=int(6*s))
    spr(96,96,hm)                                                                                                  # 4 hitmarker
    def skull(d,s,w,h):
        r=26; X_,Y_=32,30; d.ellipse([(X_-r)*s,(Y_-r)*s,(X_+r)*s,(Y_+r*.72)*s],fill=255); d.rectangle([(X_-r*.55)*s,(Y_+r*.3)*s,(X_+r*.55)*s,(Y_+r)*s],fill=255)
        for e in(-.42,.42): d.ellipse([(X_+(e-.25)*r)*s,(Y_-r*.32)*s,(X_+(e+.25)*r)*s,(Y_+r*.22)*s],fill=0)
        for e in(-.2,.2): d.line([((X_+e*r)*s,(Y_+r*.6)*s),((X_+e*r)*s,(Y_+r)*s)],fill=0,width=int(2.5*s))
    spr(64,64,skull)                                                                                               # 5 skull
    y+=spr.h+6; x=4; from prev import load
    for n in('sr','rl','fk'):                                                                                      # 6..8 weapon icons (full colour)
        i=load(f'{R_}/gen/out/icon_{n}.exr'); im=Image.fromarray((np.dstack([np.clip(i[...,:3]*2.2,0,1)**(1/2.2),i[...,3:]])*255).astype('u1')).resize((256,88),Image.LANCZOS); A.paste(im,(x,y)); rec.append((x,y,256,88,0,0,0)); x+=262
    a=np.asarray(A).astype(np.float32).copy(); bc.tex(f'{OD}/textures/hud.tex','rgba8',a,mip=True); open(f'{OD}/textures/hud.fnt','wb').write(struct.pack('<I',len(rec))+b''.join(struct.pack('<7h',*map(int,r)) for r in rec)); Image.alpha_composite(Image.new('RGBA',A.size,(40,40,60,255)),A).convert('RGB').save(R_+'/gen/out/hud.png'); print(len(rec),'hud rects')
if __name__=='__main__':
    noise(); hud()
    with X(3) as ex: list(ex.map(lambda f:f(),[lambda n=n:mat(n) for n in M]+[lambda:model('barrel','Barrel_01',.8,.8),lambda:model('crate','old_military_crate',.8,.9)]))
