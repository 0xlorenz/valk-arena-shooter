import sys,time; sys.path.insert(0,'.')
from lib import *; import arena,actors,weapons as W,fx
name=sys.argv[1]; w,h,spp=map(int,sys.argv[2:5]); t0=time.time(); reset()
Y2Z=M.Rotation(rad(90),4,'X')
def face(p,yaw,s=1.): return M.Translation(p)@M.Rotation(rad(yaw),4,'Z')@M.Scale(s,4)      # yaw 0 faces -Y (game +z)
def toward(p,q): d=V(q)-V(p); return math.degrees(math.atan2(d.x,-d.y))
def night(k=1.,moon=1.6):
    arena.lights('night',k); world('wasteland_clouds_puresky',.16,(.42,.62,1.1),rot=40,sat=.35); light('SUN',(0,0,50),moon,(.48,.66,1),1.2,target=(-16,-24,0))
    for x,z,tx,tz in((-8,-11,-8,-13.3),(8,-11,8,-13.3),(-8,11,-8,13.3),(8,11,8,13.3)): light('SPOT',G(x,11.8,z),2600,(.72,.86,1),.12,target=G(tx,0,tz),spot=26,blend=.5)
    for x,z in((-11,4),(11,-4),(-4,-17),(5,17)): light('SPOT',G(x,12.2,z),1900,(.62,.80,1),.15,target=G(x*.8,0,z*.9),spot=34,blend=.6)
def gun(c,which,arm=None,kind=None,muzzle=1.0,pl=None,ap=None,armpaint='red',key=9.):
    wm=W.mats(); T=c.matrix_world@(pl or W.PLACE[which]); {'rl':W.rocket,'sr':W.shock,'fk':W.flak}[which](wm).done(matrix=T)
    if arm: W.gauntlet(wm,armpaint).done(matrix=T@(ap or W.ARM[which]))
    at=lambda x,y,z: c.matrix_world@V((x,y,z))
    light('AREA',at(-.75,.75,.15),key,(.86,.93,1),.5,target=at(.2,-.2,-.8)); light('AREA',at(1.1,.35,-1.3),key*1.5,(.40,.66,1),.4,target=at(.25,-.2,-.7)); light('AREA',at(-.5,-.35,-1.1),key*.35,(1,.55,.25),.3,target=at(.2,-.2,-.7))
    mz=T@W.P(muzzle); 
    if kind: fx.flash(F,T@M.Translation(W.P(muzzle)),kind); light('POINT',T@W.P(muzzle+.12),14,{'o':(1,.45,.14),'v':(.45,.2,1)}[kind],.05)
    return T,mz
F=fx.fm()
PL={'rl':M.Translation((.44,-.45,-.64))@W.E(8,15,5),'sr':M.Translation((.40,-.385,-.50))@W.E(7,12,3),'fk':M.Translation((.52,-.50,-.70))@W.E(9,17,4)}
AP={'rl':M.Translation((-.15,-.12,-.46))@W.E(24,-30,24),'fk':M.Translation((-.13,-.13,-.40))@W.E(24,-30,24),'sr':M.Translation((-.08,-.06,-.34))@W.E(24,-34,30)}
if name=='reactor':
    m=arena.build(); night(1.0); c=camera(G(-7.6,1.75,9.2),G(-.4,4.0,-4),19); bpy.context.view_layer.update()
    T,mz=gun(c,'rl',True,None,.98,PL['rl'],AP['rl'])
    e=G(-5.9,3.0,.4); actors.trooper(actors.amats('blue'),face(e,toward(e,c.location)),'jump'); light('SPOT',G(-9.0,7.5,4.5),1500,(.80,.90,1),.1,target=e+V((0,0,1)),spot=30)
    p=G(-2.6,0,-7.4); actors.trooper(actors.amats('blue'),face(p,toward(p,c.location)),'aim')
    q=G(-5.15,2.95,3.4); fx.rocketshot(F,q,G(-5.6,3.9,-2)-G(-6.4,1.9,7.6),1.5); fog((-60,-60,-2),(60,60,60),.0045,(.82,.92,1))
elif name=='combo':
    m=arena.build(); night(.8); c=camera(G(-16.6,5.95,-6.8),G(-1.5,4.6,1.2),20); bpy.context.view_layer.update()
    T,mz=gun(c,'sr',True,'v',1.05,PL['sr'],AP['sr'],'blue'); hit=G(-6.0,5.2,-.4); fx.beam(F,T@W.P(1.05),hit); fx.combo(F,hit,1.05)
    dm=actors.amats('red')
    for p,yaw,roll in((G(-6.4,7.7,3.8),20,14),(G(-3.4,4.0,-4.8),-10,-24),(G(3.6,7.2,5.5),0,8)): actors.drone(dm,face(p,toward(p,c.location)+yaw,1.15)@M.Rotation(rad(roll),4,'Y'))
    p=G(-14.0,4.2,5.2); actors.trooper(dm,face(p,toward(p,c.location)),'run'); fog((-60,-60,-2),(60,60,60),.0042,(.86,.88,1))
elif name=='flak':
    m=arena.build('day',wet=.55); world('wasteland_clouds_puresky',1.0,(1.0,.97,.93),rot=150,sat=.35); light('SUN',(0,0,50),24,(1,.84,.64),.7,target=(-26,20,0)); arena.lights('day',.8)
    c=camera(G(-5.8,1.65,-6.6),G(-7.3,2.3,8),19); bpy.context.view_layer.update()
    T,mz=gun(c,'fk',True,'o',.74,PL['fk'],AP['fk'],'red',14.)
    p=G(-5.75,0,-1.3); dm=actors.amats('blue'); actors.trooper(dm,face(p,toward(p,c.location)),'run')
    p2=G(-3.0,4.2,12.0); actors.trooper(dm,face(p2,toward(p2,c.location)),'aim')
    b=B('shards'); r=random.Random(2); s0=T@W.P(.95); s1=p+V((0,0,1.25)); d=(s1-s0)
    for i in range(20): t=r.uniform(.12,.95); o=V([r.gauss(0,.30*t+.02) for _ in range(3)]); a=s0+d*t+o; dd=(d.normalized()+o*.25).normalized(); fx.streak(b,F['oh'] if i%3 else F['hot'],a-dd*r.uniform(.25,.7),a,.013)
    fx.sparks(b,F['hot'],s1+V((0,-.0,.1)),30,.12,.6,.006,3,-d.normalized()*.8,(.05,.3)); b.done(); fx.explosion(F,G(-10.4,1.2,5.6),1.0,9,1500); fog((-60,-60,-2),(60,60,60),.0045,(1,.97,.93),.55)
elif name=='wide':
    m=arena.build(); night(1.0,3.2); light('AREA',G(-6,11.5,21),500,(.6,.78,1),3.,target=G(-4,4,15)); c=camera(G(-5.2,7.7,18.2),G(.9,4.7,-3),18); r=actors.amats('red'); bl=actors.amats('blue')
    for p,q,ps,am in((G(-1.0,4.2,10.2),G(9,2,-3),'aim',r),(G(9.5,1.67,0),G(0,4,12),'run',bl),(G(5.2,0,-8.6),G(-6,1,4),'aim',bl),(G(-7.4,0,5.0),G(5,1,-8),'run',r),(G(-10.8,4.9,-14.6),G(-1,5,10),'jump',bl)): actors.trooper(am,face(p,toward(p,q)),ps)
    actors.drone(r,face(G(-5.2,8.4,4.5),25,1.1)); actors.drone(r,face(G(6.0,8.9,-3.5),-50,1.1)); 
    fx.beam(F,G(-1.0+.35,5.65,9.3),G(8.9,3.1,.1)); fx.combo(F,G(8.4,3.4,.3),.75); fx.rocketshot(F,G(-.6,2.2,-3.2+7.6),G(-7.2,1.2,5)-G(5.2,1.5,-8.6),3.); fog((-60,-60,-2),(60,60,60),.0052,(.82,.92,1))
elif name=='trooper':
    m=arena.build(); night(1.25); p=G(-7.6,0,6.6); c=camera(p+V((1.05,-2.55,1.05)),p+V((-.42,0,1.33)),30); 
    actors.trooper(actors.amats('red'),face(p,14),'aim'); d=G(-11.6,3.5,3.2); actors.drone(actors.amats('red'),face(d,24,1.0)@M.Rotation(rad(-8),4,'Y'))
    light('AREA',p+V((-2.0,-2.2,2.6)),240,(.86,.93,1),1.,target=p+V((0,0,1.4))); light('AREA',p+V((2.4,1.7,2.4)),420,(.25,.62,1),.8,target=p+V((0,0,1.3))); light('AREA',p+V((-1.8,1.6,.8)),110,(1,.42,.14),.5,target=p+V((0,0,1.2))); fog((-60,-60,-2),(60,60,60),.006,(.82,.92,1))
    c.data.dof.use_dof=True; c.data.dof.focus_distance=2.55; c.data.dof.aperture_fstop=2.8
elif name=='weapons':
    wm=W.mats(); am=arena.mats(1.); b=arena.A('st')
    for i in range(-6,7):
        for j in range(-3,7): b.box(am['tread' if (i+j)%4==0 else 'floor'],(i*1.1,j*1.1,-.06),(.542,.542,.06),.01)
    for i in range(-3,4): b.box(am['trim'],(i*1.6,4.2,2),(.75,.2,3),.04); b.box(am['trimd'],(i*1.6+.8,4.1,2),(.05,.25,3),.02)
    b.box(am['cyan'],(0,3.95,.12),(5.5,.02,.015),0); b.done()
    world('wasteland_clouds_puresky',.05,(.5,.7,1.1),sat=.3)
    for k,(fn,x,z,y) in enumerate(((W.rocket,.22,1.62,0),(W.shock,.32,1.02,-.05),(W.flak,.12,.42,-.1))): fn(wm).done(matrix=M.Translation((x,y,z))@M.Rotation(rad(-8),4,'Z')@M.Rotation(rad(90),4,'Z')@Y2Z)
    light('AREA',(-1.8,-2.2,3.2),150,(.92,.96,1),1.6,target=(0,0,1)); light('AREA',(2.6,1.8,2.2),260,(.22,.58,1),1.,target=(0,0,1)); light('AREA',(-2.6,1.6,1.4),170,(1,.42,.14),.8,target=(0,0,1)); light('AREA',(0,2.6,3.4),160,(.5,.75,1),2.,target=(0,3.6,.5))
    fog((-9,-5,-1),(9,5,6),.007,(.85,.93,1)); camera((-.24,-3.15,1.06),(-.24,0,1.02),35)
elif name.startswith('icon_'):
    wm=W.mats(); {'rl':W.rocket,'sr':W.shock,'fk':W.flak}[name[5:]](wm).done(matrix=M.Translation((.32,0,0))@M.Rotation(rad(90),4,'Z')@Y2Z)
    world('wasteland_clouds_puresky',.5,(1,1,1),sat=.2); light('AREA',(-1,-2,2.4),110,(1,1,1),1.,target=(0,0,0)); c=camera((0,-4,.25),(0,0,.01),50); c.data.type='ORTHO'; c.data.ortho_scale=1.62
t1=time.time(); render(f'{OUT}/{name}.exr' if w>1000 or 'icon' in name else f'{OUT}/d_{name}.exr',w,h,spp,transparent=name.startswith('icon_')); print(f'{name}: build {t1-t0:.0f}s render {time.time()-t1:.0f}s')
