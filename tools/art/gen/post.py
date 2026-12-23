import sys,os,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from scipy.ndimage import gaussian_filter,zoom
from prev import load
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=ROOT+'/gen/out'
LOOK={ # exposure, black, gamma, sat, shadow tint, highlight tint, bloom
 'reactor':(1.8,.030,1.10,.86,(.86,.98,1.16),(1.04,1.0,.95),.11),'combo':(1.7,.030,1.10,.88,(.88,.97,1.14),(1.03,1.0,.98),.08),'flak':(1.25,.035,1.12,.72,(.95,.96,1.08),(1.08,1.02,.92),.12),
 'wide':(2.1,.028,1.08,.88,(.86,.98,1.15),(1.05,1.0,.94),.15),'trooper':(1.7,.030,1.10,.86,(.88,.98,1.14),(1.05,1.0,.94),.12),'weapons':(1.45,.035,1.12,.86,(.90,.98,1.12),(1.04,1.0,.95),.10)}
def grade(a,name,seed=0):
    ex,bk,gm,sat,st,ht,bl=LOOK[name]; h,w=a.shape[:2]; x=np.clip(np.nan_to_num(a[...,:3]),0,200)*ex
    br=np.minimum(np.clip(x-1.1,0,None),14); B=np.zeros_like(x); s=w/1920
    for sg,k in((4,.45),(14,.30),(42,.18),(120,.10)):
        d=max(1,int(sg*s/3)); lo=br[::d,::d] if d==1 else br[:h//d*d,:w//d*d].reshape(h//d,d,w//d,d,3).mean((1,3)); lo=gaussian_filter(lo,(sg*s/d,sg*s/d,0))
        if d>1: lo=np.stack([np.asarray(Image.fromarray(lo[...,c].astype('f')).resize((w,h),Image.BICUBIC)) for c in range(3)],-1)
        B+=k*lo
    x=x+B*bl*2.2; x=np.clip(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0,1)
    yy,xx=np.mgrid[0:h,0:w]; r2=((xx/w-.5)**2+(yy/h-.5)**2*.8); x*=np.clip(1.06-r2*1.05,.45,1)[...,None]
    y=x**(1/2.2); y=np.clip((y-bk*1.6)/(1-bk*1.6),0,1)**gm; y=y+.20*(y*y*(3-2*y)-y)*2
    l=(y@np.array([.299,.587,.114]))[...,None]; y=l+(y-l)*sat; y*=np.array(st)*(1-l)+np.array(ht)*l
    y=y+.55*(y-gaussian_filter(y,(1.1*s+.2,1.1*s+.2,0))); y+=np.random.default_rng(seed).normal(0,.011,(h,w,1))*(1-l*.6)
    return Image.fromarray((np.clip(y,0,1)*255+.5).astype('u1'))
def font(sz,wt=700,f='Oxanium'):
    t=ImageFont.truetype(f'{ROOT}/fonts/{f}.ttf',int(sz)); 
    if f=='Oxanium': t.set_variation_by_axes([wt])
    return t
class Hud:
    S=2
    def __init__(s,size,col): s.w,s.h=size; s.k=s.w/1920*s.S; s.im=Image.new('RGBA',(s.w*s.S,s.h*s.S)); s.d=ImageDraw.Draw(s.im); s.c=col
    def p(s,pts): return [(x*s.k,y*s.k) for x,y in pts]
    def poly(s,pts,f=None,o=None,w=2):
        l=Image.new('RGBA',s.im.size); d=ImageDraw.Draw(l); q=s.p(pts)
        if f: d.polygon(q,fill=f)
        if o: d.line(q+[q[0]],fill=o,width=int(w*s.k),joint='curve')
        s.im.alpha_composite(l); s.d=ImageDraw.Draw(s.im)
    def text(s,x,y,t,sz,col=(255,255,255,255),anchor='ls',skew=.22,wt=700,shadow=True):
        f=font(sz*s.k,wt); bb=f.getbbox(t,anchor='ls'); W=bb[2]+int(sz*s.k); H=int(sz*s.k*1.6); l=Image.new('L',(W,H)); ImageDraw.Draw(l).text((int(sz*s.k*.3),int(H*.75)),t,font=f,fill=255,anchor='ls')
        l=l.transform(l.size,Image.AFFINE,(1,skew,-skew*H*.75,0,1,0),Image.BICUBIC); adv=f.getlength(t); ox=x*s.k-int(sz*s.k*.3)-{'l':0,'m':adv/2,'r':adv}[anchor[0]]; oy=y*s.k-int(H*.75); pos=(int(ox),int(oy))
        if shadow:
            sh=Image.new('RGBA',s.im.size); sh.paste((0,0,0,230),(pos[0]+int(2*s.k),pos[1]+int(2*s.k)),l); s.im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2*s.k)))
        q=Image.new('RGBA',s.im.size); q.paste(col[:3]+(255,),pos,l.point(lambda v:v*col[3]//255)); s.im.alpha_composite(q); s.d=ImageDraw.Draw(s.im)
    def plate(s,x,y,w,h,flip=False,a=225):
        r,g,b=s.c; sk=h*.28; pts=[(x+sk,y),(x+w,y),(x+w-sk,y+h),(x,y+h)]; 
        l=Image.new('RGBA',s.im.size); m=Image.new('L',s.im.size); ImageDraw.Draw(m).polygon(s.p(pts),fill=255); gx=np.linspace(1,0,int(w*s.k)+1); gx=gx if not flip else gx[::-1]
        g_=np.zeros((int(h*s.k)+1,len(gx),4),'u1'); sc=np.where((np.arange(g_.shape[0])//int(3*s.k))%2,1.,.72)[:,None]; t=(.35+.65*gx)[None]*sc
        g_[...,0]=np.clip(r*.75*t,0,255); g_[...,1]=np.clip(g*.75*t,0,255); g_[...,2]=np.clip(b*.75*t,0,255); g_[...,3]=(a*(.30+.70*gx))[None]
        l.paste(Image.fromarray(g_),(int(x*s.k),int(y*s.k))); l.putalpha(ImageChops.multiply(l.getchannel('A'),m)); s.im.alpha_composite(l); s.d=ImageDraw.Draw(s.im)
        e=(min(r+70,255),min(g+70,255),min(b+70,255),230); s.d.line(s.p([(x,y+h),(x+w-sk,y+h)]),fill=e,width=int(3*s.k)); xx=x if not flip else x+w-sk-46; s.d.line(s.p([(xx,y+h+6),(xx+46,y+h+6)]),fill=(255,255,255,200),width=int(3*s.k))
    def cross(s,x,y,r,col=(130,255,150,255)): 
        a=r*.36; s.poly([(x-a,y-r),(x+a,y-r),(x+a,y-a),(x+r,y-a),(x+r,y+a),(x+a,y+a),(x+a,y+r),(x-a,y+r),(x-a,y+a),(x-r,y+a),(x-r,y-a),(x-a,y-a)],col)
    def bolt(s,x,y,r,col): s.poly([(x+r*.25,y-r),(x-r*.6,y+r*.15),(x-r*.05,y+r*.15),(x-r*.25,y+r),(x+r*.6,y-r*.15),(x+r*.05,y-r*.15)],col)
    def shield(s,x,y,r,col): s.poly([(x-r*.8,y-r*.8),(x,y-r),(x+r*.8,y-r*.8),(x+r*.65,y+r*.25),(x,y+r),(x-r*.65,y+r*.25)],None,col,3)
    def skull(s,x,y,r):
        c=(235,232,215,255); k=s.k; s.d.ellipse([(x-r)*k,(y-r)*k,(x+r)*k,(y+r*.7)*k],fill=c); s.d.rectangle([(x-r*.55)*k,(y+r*.3)*k,(x+r*.55)*k,(y+r)*k],fill=c)
        for e in(-.42,.42): s.d.ellipse([(x+(e-.24)*r)*k,(y-r*.3)*k,(x+(e+.24)*r)*k,(y+r*.2)*k],fill=(20,18,16,255))
        for e in(-.2,.2): s.d.line([((x+e*r)*k,(y+r*.6)*k),((x+e*r)*k,(y+r)*k)],fill=(20,18,16,255),width=int(2*k))
    def weapons(s,sel):
        items=[('sr','4',.7),('fk','6',.45),('rl','8',.85)]; x=960-3*168/2; y=966
        for i,(n,key,am) in enumerate(items):
            on=n==sel; X=x+i*168; r,g,b=s.c; W=160; H=84 if on else 70; Y=y+84-H
            s.poly([(X+14,Y),(X+W,Y),(X+W-14,Y+H),(X,Y+H)],(int(r*.45),int(g*.45),int(b*.45),170) if on else (8,10,14,120),(min(r+90,255),min(g+90,255),min(b+90,255),255) if on else (150,160,170,70),2.5 if on else 1.2)
            ic=Image.fromarray((np.dstack([np.clip(IC[n][...,:3]*(2.4 if on else 1.3),0,1)**(1/2.2),IC[n][...,3:]])*255).astype('u1')); wd=138 if on else 118; ic=ic.resize((int(wd*s.k),int(wd*s.k*ic.height/ic.width)),Image.LANCZOS)
            if not on: ic.putalpha(ic.getchannel('A').point(lambda v:int(v*.75)))
            s.im.alpha_composite(ic,(int((X+W/2)*s.k-ic.width/2),int((Y+H*.42)*s.k-ic.height/2))); s.d=ImageDraw.Draw(s.im)
            s.text(X+16,Y+H-9,key,17,(255,255,255,230)); s.d.rectangle([(X+42)*s.k,(Y+H-19)*s.k,(X+138)*s.k,(Y+H-12)*s.k],fill=(0,0,0,150)); s.d.rectangle([(X+42)*s.k,(Y+H-19)*s.k,(X+42+96*am)*s.k,(Y+H-12)*s.k],fill=(255,255,255,235) if on else (200,205,210,170))
    def base(s,hp,armor,ammo,frags,rank,clock,sel,crosshair):
        s.plate(26,946,330,104); s.cross(74,996,24); s.text(116,1028,str(hp),84); s.plate(26,872,196,58,a=205); s.shield(66,901,17,(255,214,110,255)); s.text(100,921,str(armor),44)
        s.plate(1564,946,330,104,True); s.text(1836,1028,str(ammo),84,anchor='rs'); s.bolt(1604,998,24,(255,214,110,255))
        s.plate(1604,26,290,78,True); s.text(1806,88,str(frags),62,anchor='rs'); s.skull(1850,62,22); s.text(1880,142,rank,30,(225,230,235,255),anchor='rs')
        s.plate(26,26,250,62); s.text(58,74,clock,44); s.weapons(sel); getattr(s,'x_'+crosshair)()
    def ring(s,x,y,r,c,w=2,a0=0,a1=360): s.d.arc([(x-r)*s.k,(y-r)*s.k,(x+r)*s.k,(y+r)*s.k],a0,a1,fill=c,width=int(w*s.k))
    def x_rl(s):
        c=(225,235,245,200)
        for i in range(3): a=math.radians(-90+120*i); s.ring(960+21*math.cos(a),540+21*math.sin(a),17,c,2.4)
        for i in range(3): s.ring(960,540,47,c,3,-60+120*i-28,-60+120*i+28)
        s.ring(960,540,2.5,(255,255,255,255),3)
    def x_sr(s):
        c=(220,200,255,230); s.ring(960,540,25,c,2.2,20,160); s.ring(960,540,25,c,2.2,200,340)
        for a in(0,90,180,270): q=math.radians(a); s.d.line(s.p([(960+13*math.cos(q),540+13*math.sin(q)),(960+36*math.cos(q),540+36*math.sin(q))]),fill=c,width=int(2.2*s.k))
        s.ring(960,540,2.5,(255,255,255,255),3)
    def x_fk(s):
        c=(255,90,70,240)
        for a in(45,135,225,315): s.ring(960,540,40,c,3.4,a-24,a+24); q=math.radians(a); s.d.line(s.p([(960+27*math.cos(q),540+27*math.sin(q)),(960+36*math.cos(q),540+36*math.sin(q))]),fill=c,width=int(3*s.k))
        s.ring(960,540,2.5,(255,90,70,255),3)
    def radar(s,cx,cy,R,me,yaw,dots):
        l=Image.new('RGBA',s.im.size); d=ImageDraw.Draw(l); k=s.k; m=Image.new('L',s.im.size); ImageDraw.Draw(m).ellipse([(cx-R)*k,(cy-R)*k,(cx+R)*k,(cy+R)*k],fill=255); d.rectangle([0,0,*s.im.size],fill=(6,9,10,185))
        f=lambda x,z:((cx+x*R/31)*k,(cy+z*R/31)*k); box=lambda x0,z0,x1,z1,c:d.rectangle([*f(x0,z0),*f(x1,z1)],fill=c)
        o=(108,106,62,215); br=(168,164,96,235)
        for q in((-22,-22,22,-14.5),(-22,14.5,22,22),(-22,-14.5,-14.5,14.5),(14.5,-14.5,22,14.5),(-3.2,-14.5,3.2,-8.5),(-3.2,8.5,3.2,14.5)): box(*q,o)
        for q in((-14.5,-2.4,-6.2,2.4),(6.2,-2.4,14.5,2.4)): box(*q,(78,78,50,215))
        for x in(-11,11):
            for z in(-11,11): box(x-1.4,z-1.4,x+1.4,z+1.4,br)
        for x in(-5.4,5.4):
            for z in(-10.8,10.8): d.ellipse([*f(x-1.2,z-1.2),*f(x+1.2,z+1.2)],fill=(60,200,255,255))
        d.ellipse([*f(-2.3,-2.3),*f(2.3,2.3)],fill=(60,200,255,255)); d.rectangle([*f(-22,-22),*f(22,22)],outline=(235,230,190,255),width=int(2*k))
        x,z=me; a=math.radians(yaw); d.polygon([f(x,z),f(x+9*math.cos(a-.5),z+9*math.sin(a-.5)),f(x+9*math.cos(a+.5),z+9*math.sin(a+.5))],fill=(80,255,120,120)); d.ellipse([*f(x-.9,z-.9),*f(x+.9,z+.9)],fill=(120,255,150,255))
        for x,z,c in dots: d.ellipse([*f(x-1.1,z-1.1),*f(x+1.1,z+1.1)],fill=c)
        l.putalpha(ImageChops.multiply(l.getchannel('A'),m)); s.im.alpha_composite(l); s.d=ImageDraw.Draw(s.im); s.ring(cx,cy,R+3,s.c+(255,),6); s.ring(cx,cy,R-6,(0,0,0,160),2)
    def teamscore(s,rd,bl):
        for x,c,t,fl in((700,(190,20,22),rd,False),(980,(30,70,200),bl,True)): o=s.c; s.c=c; s.plate(x,24,240,70,fl,190); s.c=o; s.text(x+(196 if not fl else 44),80,str(t),58,anchor='rs' if not fl else 'ls')
    def over(s,img):
        hud=s.im.resize((s.w,s.h),Image.LANCZOS); g=hud.filter(ImageFilter.GaussianBlur(7*s.w/1920)); a=np.asarray(g).astype('f')/255; base=np.asarray(img).astype('f')/255; base=1-(1-base)*(1-a[...,:3]*a[...,3:]*.35)
        r=Image.fromarray((np.clip(base,0,1)*255).astype('u1')).convert('RGBA'); r.alpha_composite(hud); return r.convert('RGB')
IC={}
def hud(img,name):
    if not IC:
        for n in('rl','sr','fk'): IC[n]=load(f'{OUT}/icon_{n}.exr')
    if name=='reactor':
        H=Hud(img.size,(150,112,52)); H.base(84,50,9,14,'1st / +2','07:42','rl','rl'); 
        for i,t in enumerate(('1st: You','2nd: Sigrun','3rd: Hildr')): H.text(1880,182+i*32,t,24,(205,210,215,220),anchor='rs',wt=500)
    elif name=='combo':
        H=Hud(img.size,(112,66,205)); H.base(112,75,31,21,'1st / +6','03:18','sr','sr'); H.text(960,300,'SHOCK COMBO!',66,(214,178,255,255),anchor='ms'); H.text(960,346,'You fragged Gondul',30,(240,240,245,255),anchor='ms',wt=500)
    elif name=='flak':
        H=Hud(img.size,(165,24,26)); H.base(63,20,17,0,'','05:05','fk','fk'); 
        H.im.paste((0,0,0,0),(int(1590*H.k),0,int(1920*H.k),int(160*H.k))); H.d=ImageDraw.Draw(H.im); H.teamscore(2,1); H.radar(1744,176,146,(-5.8,-6.6),95,[(-7.9,-.6,(80,140,255,255)),(-3,12,(80,140,255,255)),(13,-17,(255,70,60,255)),(8,-9,(255,70,60,255))])
    else: return img
    return H.over(img)
def label(img,name):
    if name!='weapons': return img
    H=Hud(img.size,(150,112,52)); 
    for y,n,t,c in((236,'ROCKET LAUNCHER','Tri-barrel rotary drum',(255,120,90)),(548,'SHOCK RIFLE','Twin-rail plasma accelerator',(200,165,255)),(850,'FLAK CANNON','Furnace-jaw shrapnel thrower',(255,196,96))):
        H.d.rectangle([84*H.k,(y-38)*H.k,90*H.k,(y+40)*H.k],fill=c+(255,)); H.text(108,y,n,40); H.text(108,y+40,t,27,(200,208,216,255),wt=400,skew=0)
    return H.over(img)
if __name__=='__main__':
    pre=sys.argv[1]
    for n in sys.argv[2:]:
        g=grade(load(f'{OUT}/{pre}{n}.exr'),n); g.save(f'{OUT}/{pre}{n}_clean.png'); hud(label(g,n),n).save(f'{OUT}/{pre}{n}.png')
