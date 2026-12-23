from lib import *
RND=random.Random(7)
def mats(wet=1.):
    m={}
    m['floor']=pbr('a_floor','damaged_concrete_floor',.28,sat=.35,val=1.5,tint=(.80,.88,1),rough=(.25,.95),bump=.03,wet=wet,grime=.55)
    m['stone']=pbr('a_stone','concrete_wall_008',.33,sat=.35,val=.55,tint=(.85,.92,1),rough=(.45,1),bump=.03,grime=.75,streak=.8,ao=.5)
    m['stone2']=pbr('a_stone2','stone_brick_wall_001',.30,sat=.3,val=.75,tint=(.85,.92,1),rough=(.4,1),bump=.09,grime=.5,streak=.6)
    m['brick']=pbr('a_brick','castle_brick_broken_06',.42,sat=.55,val=.62,tint=(.9,.88,.95),rough=(.4,1),bump=.07,grime=.6,streak=.75)
    m['trim']=pbr('a_trim','metal_plate_02',.55,sat=.45,val=1.1,tint=(.75,.82,.95),metal=.9,rough=(.25,.75),bump=.03,grime=.45,streak=.5,wear=((.42,.40,.38),.025,.7))
    m['trimd']=pbr('a_trimd','rust_coarse_01',.7,sat=.4,val=.5,tint=(.8,.85,1),metal=.85,rough=(.3,.8),bump=.01,grime=.5,streak=.5)
    m['tread']=pbr('a_tread','metal_plate',.9,sat=.3,val=1.2,tint=(.8,.88,1),metal=.9,rough=(.2,.7),bump=.02,grime=.4,wet=.6*wet)
    m['rust']=pbr('a_rust','rusty_metal_04',.5,sat=.7,val=.75,metal=.4,rough=(.35,.9),bump=.02,grime=.5,streak=.6)
    m['rubble']=pbr('a_rubble','rubble',.6,sat=.3,val=.7,tint=(.85,.92,1),rough=(.5,1),bump=.1)
    m['black']=plain('a_black',(.01,.011,.013),0,.6)
    m['cyan']=emit('a_cyan',(.10,.60,1),16); m['cyanh']=emit('a_cyanh',(.35,.78,1),55,.6,3); m['amber']=emit('a_amber',(1,.42,.10),14)
    m['neonr']=emit('a_neonr',(1,.05,.04),14); m['neonb']=emit('a_neonb',(.12,.35,1),18); m['green']=emit('a_green',(.10,.9,.45),6); m['white']=emit('a_white',(.75,.88,1),18)
    m['field']=glow('a_field',(.08,.42,1),3.2,1.6)
    m['win']=windows('a_win',(.25,.62,.72),1.5,(1.333,1.333,.8),.25); m['winw']=windows('a_winw',(1,.55,.22),2.2,(1.333,1.333,.8),.45)
    m['city']=windows('a_city',(.45,.75,1),.55,(.8,.8,.42),.80,True)
    m['holo']=screenmat('a_holo',(1,.10,.05),5)
    return m
def windows(name,col,s,sc,thr,wall=False):
    t=NT(name); v=t.coord(sc); f=t.n('ShaderNodeVectorMath',operation='FLOOR'); o=t.n('ShaderNodeVectorMath',operation='ADD'); t.l(v,o.inputs[0]); o.inputs[1].default_value=(.013,.017,.011); t.l(o.outputs[0],f.inputs[0])
    w=t.n('ShaderNodeTexWhiteNoise'); t.l(f.outputs[0],w.inputs[0]); on=t.ramp(w.outputs[0],thr,thr+.25,.04,1.)
    dirt=t.ramp(t.noise(t.coord(1.),1.3,6,.7),.35,.7,.12,1.)
    st=t.math('MULTIPLY',t.math('MULTIPLY',on,dirt),s)
    if wall:
        fr=t.n('ShaderNodeVectorMath',operation='FRACTION'); t.l(o.outputs[0],fr.inputs[0]); x=t.n('ShaderNodeSeparateXYZ'); t.l(fr.outputs[0],x.inputs[0]); st=t.math('MULTIPLY',st,t.math('GREATER_THAN',x.outputs[2],.45))
    b=t.n('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value=C(.02,.025,.03); b.inputs['Roughness'].default_value=.6 if wall else .12
    b.inputs['Emission Color'].default_value=C(*col); t.l(st,b.inputs['Emission Strength']); t.l(b.outputs[0],t.out.inputs[0]); MATS[name]=t.m; return t.m
def screenmat(name,col,s):
    t=NT(name); v=t.coord(1.); w=t.n('ShaderNodeTexWave',bands_direction='Z'); t.l(v,w.inputs[0]); w.inputs['Scale'].default_value=9
    n=t.ramp(t.noise(v,1.1,5,.7,1.),.38,.68,.08,1.)
    e=t.n('ShaderNodeEmission'); e.inputs[0].default_value=C(*col); t.set(e.inputs[1],t.math('MULTIPLY',t.math('MULTIPLY',n,s),t.ramp(w.outputs[1],0,1,.55,1.)))
    t.l(e.outputs[0],t.out.inputs[0]); MATS[name]=t.m; return t.m
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
class A(B):
    def __init__(s,n): super().__init__(n,up=V((0,0,1)))
    def gb(s,mat,x0,y0,z0,x1,y1,z1,bev=.03):
        a,b=G(x0,y0,z0),G(x1,y1,z1); s.box(mat,(a+b)/2,[abs(q)/2 for q in b-a],bev)
    def gc(s,mat,c,h,bev=.03): s.gb(mat,c[0]-h[0],c[1]-h[1],c[2]-h[2],c[0]+h[0],c[1]+h[1],c[2]+h[2],bev)
    def bar(s,mat,p,q,w,h=None,bev=.006): h=h or w; s.sweep(mat,[p,q],[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)],bev,up=Z if abs((V(q)-V(p)).normalized().z)<.95 else X)
    def truss(s,m,p,q,w,h,n):
        p,q=V(p),V(q); d=(q-p); L=d.length; d.normalize(); r=d.cross(Z).normalized()
        for a in(-1,1):
            for z in(-1,1): s.bar(m['trim'],p+r*a*w/2+Z*z*h/2,q+r*a*w/2+Z*z*h/2,.20,.16,.015)
            for i in range(n):
                a0=p+d*L*i/n+r*a*w/2; a1=p+d*L*(i+1)/n+r*a*w/2; k=1 if i%2 else -1
                s.bar(m['trimd'],a0+Z*h/2*k,a1-Z*h/2*k,.11,.07); s.bar(m['trimd'],a0+Z*h/2,a0-Z*h/2,.12,.09)
                for zz in(-1,1): s.gusset(m,a0+Z*h/2*zz,r*a)
        for i in range(n+1):
            c=p+d*L*i/n
            for z in(-1,1): s.bar(m['trimd'],c-r*w/2+Z*z*h/2,c+r*w/2+Z*z*h/2,.10,.08)
    def gusset(s,m,c,n):
        t=n.cross(Z); s.box(m['trim'],c+n*.09,(abs(n.x)*.02+abs(t.x)*.2,abs(n.y)*.02+abs(t.y)*.2,.14),.006)
        for i in(-1,1):
            for j in(-1,1): s.bolt(m['trimd'],c+n*.115+t*i*.13+Z*j*.08,n,.022,.015)
def archpts(w,h,n=12,z0=0.):
    """pointed arch: half width w, spring height z0, apex z0+h"""
    R=(w*w+h*h)/(2*w); out=[(-w,z0)]; cx=R-w
    a_end=math.asin(h/R)
    for i in range(1,n+1): a=a_end*i/n; out.append((cx-R*math.cos(a),z0+R*math.sin(a)))
    return out+[(-x,z) for x,z in out[-2::-1]]
def wall_side(b,m,M_,seed):
    """one perimeter wall in local frame: x along wall, y into arena, z up. wall face at y=-21.5"""
    r=random.Random(seed); b.push(M_); F=-21.5
    b.box(m['brick'],(0,F-.75,2.45),(23,.75,2.95),.02); b.box(m['brick'],(0,F-.75,13.0),(23,.75,1.6),.02)
    # string courses / cornices
    for z,h,d in((.35,.35,.28),(5.4,.16,.34),(5.1,.10,.20),(11.35,.14,.30),(14.55,.22,.45),(14.2,.12,.28)): b.box(m['stone'],(0,F-.1,z),(22.6,.1+d,h),.03)
    for i in range(46): 
        if i%2==0: b.box(m['stone'],(-22+i*.98,F+.25,14.0),(.16,.22,.20),.02,taper=(1,1))
    ps=[-21+10.5*i for i in range(5)]
    for p in ps:
        b.box(m['stone'],(p,F-.2,8.4),(1.3,1.0,3.2),.05); b.box(m['stone'],(p,F+.15,2.6),(1.15,.55,2.7),.05)
        for s in(-1,1): b.box(m['stone'],(p+s*.85,F+.86,8.2),(.22,.12,2.7),.03); b.box(m['stone'],(p+s*.8,F+.74,2.8),(.18,.10,2.0),.03)
        b.box(m['trim'],(p,F+.7,6.2),(.45,.45,6.2),.04)
        for z in(1.2,3.6,6.4,9.0,11.6): 
            b.box(m['trimd'],(p,F+.72,z),(.56,.52,.14),.02)
            for s in(-.4,.4): b.bolt(m['trim'],(p+s,F+1.25,z),(0,1,0),.045,.03)
        b.box(m['cyan'],(p,F+1.16,7.7),(.05,.02,.75),.004); b.box(m['black'],(p,F+1.15,7.7),(.13,.012,.86),.01)
        b.prism(m['stone'],[(-1.35,0),(-1.1,.9),(0,2.6),(1.1,.9),(1.35,0)],(p,F-.9,14.75),(1,0,0),(0,0,1),(0,1.4,0),.05)
    for i in range(4):
        c=(ps[i]+ps[i+1])/2; w=3.95
        # clerestory: pointed arch infill, mouldings, tracery
        ap=archpts(3.35,3.6,14,7.2)
        for a,q in zip(ap,ap[1:]): b.prism(m['stone'],[(a[0],a[1]),(q[0],q[1]),(q[0],11.42),(a[0],11.42)],(c,F-1.2,0),(1,0,0),(0,0,1),(0,1.1,0),0)
        for s in(-1,1): b.box(m['stone'],(c+s*3.65,F-.65,8.4),(.32,.55,3.05),.02)
        path=[(c-3.35,F-.05,5.5)]+[(c+x,F-.05,z) for x,z in ap]+[(c+3.35,F-.05,5.5)]
        b.sweep(m['stone'],path,[(-.16,-.2),(.16,-.2),(.16,.14),(.05,.24),(-.05,.24),(-.16,.14)],.02,up=Y)
        for s in(-1,1):
            q=archpts(1.55,1.7,8,7.9); b.sweep(m['trimd'],[(c+s*1.68-1.55,F-.6,5.5)]+[(c+s*1.68+x,F-.6,z) for x,z in q]+[(c+s*1.68+1.55,F-.6,5.5)],[(-.09,-.12),(.09,-.12),(.09,.12),(-.09,.12)],.01,up=Y)
            for g in(-.75,0,.75): b.box(m['trimd'],(c+s*1.68+g,F-.6,7.2),(.025,.03,1.9),0)
            for z in(6.2,7.0,7.8,8.6): b.box(m['trimd'],(c+s*1.68,F-.6,z),(1.5,.03,.025),0)
            if r.random()<.75: b.box(m['win' if r.random()<.7 else 'winw'],(c+s*1.68,F-.68,7.3),(1.5,.01,1.9),0)
        b.ring(m['trimd'],(c,F-.6,9.75),(0,1,0),.62,.12,.22,28,.01)
        for k in range(6): a=math.tau*k/6; b.bar(m['trimd'],V((c,F-.6,9.75)),V((c+.6*math.cos(a),F-.6,9.75+.6*math.sin(a))),.05)
        # lower wall: blind arches with doors / windows / vents
        ap=archpts(1.9,1.5,10,2.6); b.sweep(m['stone'],[(c-1.9,F+.05,0)]+[(c+x,F+.05,z) for x,z in ap]+[(c+1.9,F+.05,0)],[(-.17,-.1),(.17,-.1),(.17,.14),(-.17,.14)],.02,up=Y)
        k=r.choice('dwv')
        if k=='d':
            b.box(m['trim'],(c,F+.03,1.5),(1.7,.05,1.5),.02); b.box(m['black'],(c,F+.085,1.5),(.02,.01,1.5),0)
            for s in(-1,1):
                for z in(.6,1.4,2.2): b.box(m['trimd'],(c+s*.85,F+.1,z),(.68,.03,.30),.02)
            b.box(m['amber'],(c,F+.12,3.12),(.7,.02,.05),.005)
        elif k=='w':
            b.box(m['winw' if r.random()<.35 else 'win'],(c,F+.01,2.0),(1.7,.02,1.3),0)
            for g in range(5): b.box(m['trimd'],(c-1.7+g*.85,F+.05,2.0),(.035,.04,1.3),.004)
            for g in range(5): b.box(m['trimd'],(c,F+.05,.7+g*.65),(1.7,.04,.03),.004)
        else:
            b.box(m['trimd'],(c,F+.04,1.7),(1.5,.06,1.2),.02)
            for g in range(12): b.box(m['trim'],(c,F+.12,.65+g*.19),(1.4,.05,.05),.005,M.Rotation(rad(35),4,'X'))
        # pipes + conduit
        for z,rr in((4.55,.11),(4.28,.07)): 
            b.cyl(m['rust'],(c-4.0,F+.28,z),(c+4.0,F+.28,z),rr,None,16,0)
            for g in(-3,-1,1,3): b.ring(m['trimd'],(c+g,F+.28,z),(1,0,0),rr+.02,.05,.09,16,.004)
    b.pop()
def pillar(b,m,px,pz):
    c=G(px,0,pz); b.push(M.Translation(c)); sx,sy=(-1 if px>0 else 1),(1 if pz>0 else -1)
    b.box(m['stone'],(0,0,6.2),(1.0,1.0,6.2),.05)
    for s in(-1,1):
        for q in(-1,1): b.box(m['stone'],(s*.93,q*.93,6.3),(.22,.22,5.6),.05)
        for z0,z1 in((1.25,3.7),(4.8,11.4)):
            for ax in(0,1):
                for e in(-.42,.42):
                    p=[0,0,(z0+z1)/2]; h=[0,0,(z1-z0)/2]; p[ax]=s*1.03; p[1-ax]=e; h[ax]=.07; h[1-ax]=.09; b.box(m['trimd'],p,h,.015)
    for z,h,w in((.45,.45,1.45),(.98,.10,1.36),(4.2,.42,1.40),(4.72,.08,1.5),(3.7,.08,1.48),(11.7,.10,1.36),(12.2,.5,1.5)):
        b.box(m['trim'],(0,0,z),(w,w,h),.035)
    for s in(-1,1):
        for e in(-1.1,-.4,.4,1.1):
            for z in(.45,4.2,12.2):
                w=1.45 if z<1 else 1.4 if z<5 else 1.5
                b.bolt(m['trimd'],(s*w,e,z+.2),(s,0,0),.05,.03); b.bolt(m['trimd'],(e,s*w,z+.2),(0,s,0),.05,.03); b.bolt(m['trimd'],(s*w,e,z-.2),(s,0,0),.05,.03); b.bolt(m['trimd'],(e,s*w,z-.2),(0,s,0),.05,.03)
    # recessed amber sconces (as in arena.valk)
    b.box(m['black'],(sx*1.06,0,2.55),(.05,.30,1.0),.01); b.box(m['amber'],(sx*1.12,0,2.55),(.03,.11,.82),.01)
    b.box(m['black'],(0,sy*1.06,7.6),(.30,.05,1.6),.01); b.box(m['amber'],(0,sy*1.12,7.6),(.11,.03,1.4),.01)
    for z in(1.85,2.55,3.25): b.box(m['trimd'],(sx*1.16,0,z),(.05,.34,.05),.01)
    for z in(6.4,7.2,8.0,8.8): b.box(m['trimd'],(0,sy*1.16,z),(.34,.05,.05),.01)
    b.pop()
def rail(b,m,p,q,n=None):
    p,q=V(p),V(q); L=(q-p).length; n=n or max(2,int(L/1.4))
    for i in range(n+1):
        c=p.lerp(q,i/n); b.box(m['trimd'],c+Z*.5,(.035,.035,.5),.006); b.box(m['trim'],c+Z*.04,(.08,.08,.04),.008)
    for z,w in((1.02,.075),(.62,.04),(.30,.04)): b.bar(m['trimd'],p+Z*z,q+Z*z,w)
def deck(b,m,x0,z0,x1,z1,uy=4.2):
    b.gb(m['floor'],x0,uy-.30,z0,x1,uy,z1,.02); b.gb(m['trimd'],x0+.05,uy-.5,z0+.05,x1-.05,uy-.3,z1-.05,.02)
def neon(b,mat,pts,r=.03,close=False): b.sweep(mat,pts,[(r*math.cos(math.tau*i/8),r*math.sin(math.tau*i/8)) for i in range(8)],close=close)
def valkyrie(b,m,T,s=1.):
    "original winged-helm neon emblem"
    b.push(T@M.Scale(s,4))
    for sx in(-1,1):
        for k in range(5):
            y=.55-k*.26; L=2.0-k*.30
            neon(b,m['neonb'],spline([(sx*.42,0,y-.28),(sx*(.42+L*.45),0,y+.08),(sx*(.42+L),0,y+.62-k*.05),(sx*(.5+L*.55),0,y-.10),(sx*.46,0,y-.36)],8),.022)
    neon(b,m['neonr'],spline([(-.36,0,-.7),(-.40,0,.1),(-.27,0,.62),(0,0,.95),(.27,0,.62),(.40,0,.1),(.36,0,-.7)],8),.028)
    neon(b,m['neonr'],[(-.36,0,-.7),(-.12,0,-.95),(-.08,0,-.1),(-.26,0,.02),(-.26,0,.16),(0,0,.10),(.26,0,.16),(.26,0,.02),(.08,0,-.1),(.12,0,-.95),(.36,0,-.7)],.028)
    b.pop()
def text(s,font,size,mat,T,ext=.01,outline=0):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.font=bpy.data.fonts.load(f'{ROOT}/fonts/{font}.ttf',check_existing=True); c.size=size; c.extrude=ext; c.align_x='CENTER'; c.align_y='CENTER'
    if outline: c.fill_mode='NONE'; c.extrude=0; c.bevel_depth=outline
    o=bpy.data.objects.new('t',c); bpy.context.scene.collection.objects.link(o); c.materials.append(mat); o.matrix_world=T; return o
def reactor(b,m):
    O=lambda pr,mt,n=8,bev=.03: b.lathe(m[mt],(0,0,0),(0,0,1),pr,n,bev,a0=rad(22.5) if n==8 else 0)
    O([(2.5,-1.0),(2.5,-.55),(2.3,-.45),(2.3,-.1),(2.15,0),(2.15,.25),(1.95,.35),(1.95,.6)],'trim'); O([(1.75,.6),(1.6,.75),(1.1,.8),(.9,1.05),(.6,1.05)],'trimd',32,.02)
    b.torus(m['cyanh'],(0,0,.80),(0,0,1),1.32,.045); b.torus(m['cyan'],(0,0,.31),(0,0,1),2.02,.03,8)
    O([(.6,11.2),(1.0,10.9),(1.0,11.2),(2.0,11.25),(2.4,11.5),(2.4,12.0),(3.0,12.6),(3.0,13.4)],'trim'); b.torus(m['cyanh'],(0,0,11.15),(0,0,1),1.5,.05)
    for i in range(8):
        a=math.tau*i/8; R=M.Rotation(a,4,'Z'); b.push(R)
        b.box(m['trimd'],(2.25,0,-.1),(.18,.42,.42),.03); b.box(m['cyan'],(2.44,0,-.1),(.012,.22,.05),.005)
        b.prism(m['trim'],[(1.75,.55),(2.05,.55),(1.72,1.75),(1.30,2.25),(1.18,2.1),(1.45,1.5)],(0,-.11,0),(1,0,0),(0,0,1),(0,.22,0),.02)
        b.prism(m['trim'],[(1.75,11.4),(2.05,11.4),(1.72,10.2),(1.30,9.7),(1.18,9.85),(1.45,10.45)],(0,-.11,0),(1,0,0),(0,0,1),(0,.22,0),.02)
        b.box(m['cyanh'],(1.23,0,2.17),(.045,.06,.05),.01); b.box(m['cyanh'],(1.23,0,9.78),(.045,.06,.05),.01)
        for z in(.72,1.2): b.bolt(m['trimd'],(1.80-(z-.72)*.2,.12,z),(0,1,0),.04,.03); b.bolt(m['trimd'],(1.80-(z-.72)*.2,-.12,z),(0,-1,0),.04,.03)
        b.pop()
def ring(b,m):
    "one gimbal ring, centred on the origin, axis +Z"
    b.ring(m['trimd'],(0,0,0),(0,0,1),2.12,.24,.20,64,.02); b.torus(m['cyan'],(0,0,0),(0,0,1),1.985,.028,64)
    for k in range(12):
        a=k*30; b.arc(m['trim'],(0,0,-.17),(0,0,.17),2.18,2.40,a+3,a+27,6,.02)
        q=rad(a); b.push(M.Rotation(q,4,'Z')); b.box(m['trimd'],(2.30,0,0),(.13,.10,.22),.02)
        if k%3==0: b.box(m['cyan'],(2.435,0,0),(.01,.04,.12),.004); b.prism(m['trim'],[(1.98,-.1),(1.66,-.04),(1.66,.04),(1.98,.1)],(0,-.07,0),(1,0,0),(0,0,1),(0,.14,0),.01)
        b.pop()
def rings(b,m,tilt=(14,-22,8)):
    for z,t,ax in zip((3.6,5.9,8.2),tilt,'XYX'): b.push(M.Translation((0,0,z))@M.Rotation(rad(t),4,ax)); ring(b,m); b.pop()
def plasma(b,m,seed=1):
    # plasma column
    r=random.Random(seed); pr=[]
    for i in range(70): t=i/69; pr.append((.16+.10*math.sin(t*19+seed)*math.sin(t*41)+.16*abs(2*t-1)**5+.05*r.random(),.95+t*10.1))
    b.lathe(m['cyanh'],(0,0,0),(0,0,1),pr,24)
    b.lathe(m['field'],(0,0,0),(0,0,1),[(p*2.7+.12,z) for p,z in pr[::3]],32); b.lathe(m['field'],(0,0,0),(0,0,1),[(.95+.18*math.sin(i*.9),1+i*.5) for i in range(21)],40)
    for k in range(26):
        a=r.random()*math.tau; z=r.uniform(1.2,10.5); d=V((math.cos(a),math.sin(a),0)); L=r.uniform(.9,1.8)
        pts=lightning(d*.2+Z*z,d*L+Z*(z+r.uniform(-1.6,1.6)),.22,r.random()); b.sweep(m['cyanh'],pts,[(.010*math.cos(q),.010*math.sin(q)) for q in(0,2.1,4.2)])
def build(mood='night',props=True,wet=1.,neons=True,cityon=True,live=True,ringson=True,plasmaon=True,pillars=True,core=True):
    m=mats(wet); b=A('arena'); uy=4.2; day=mood=='day'
    # ---- courtyard floor: individual worn slabs over a base
    b.gb(m['black'],-22,-.6,-22,22,-.12,-4.6,0); b.gb(m['black'],-22,-.6,4.6,22,-.12,22,0); b.gb(m['black'],-22,-.6,-4.6,-4.6,-.12,4.6,0); b.gb(m['black'],4.6,-.6,-4.6,22,-.12,4.6,0)
    S=2.2
    for i in range(20):
        for j in range(20):
            x=-22+i*S; z=-22+j*S
            if abs(x+S/2)<4.8 and abs(z+S/2)<4.8: continue
            dz=RND.uniform(-.012,.004); g=.014
            b.box(m['tread' if (i in(3,16) or j in(3,16)) and True else 'floor'],G(x+S/2,-.09+dz,z+S/2),(S/2-g,S/2-g,.09),.016,M.Rotation(rad(RND.uniform(-.12,.12)),4,'X'))
    for x0,z0,x1,z1 in((-4.8,-5,4.8,-4.4),(-4.8,4.4,4.8,5),(-5,-4.4,-4.4,4.4),(4.4,-4.4,5,4.4)): b.gb(m['trim'],x0,-.8,z0,x1,.03,z1,.03)
    b.gb(m['tread'],-4.6,-1.5,-4.6,4.6,-1,4.6,.02)
    for s in(-1,1):
        b.gb(m['cyan'],-4.35,-.32,s*4.38-.02,4.35,-.24,s*4.38+.02,0); b.gb(m['cyan'],s*4.38-.02,-.32,-4.35,s*4.38+.02,-.24,4.35,0)
        for k in range(8): b.gb(m['trimd'],-4.3+k*1.15,-.95,s*4.38-.06,-4.1+k*1.15,-.1,s*4.38+.06,.02); b.gb(m['trimd'],s*4.38-.06,-.95,-4.3+k*1.15,s*4.38+.06,-.1,-4.1+k*1.15,.02)
    if core: reactor(b,m)
    if live or ringson: rings(b,m)
    if live or plasmaon: plasma(b,m)
    # ---- galleries
    deck(b,m,-22,-22,22,-14.5); deck(b,m,-22,14.5,22,22); deck(b,m,-22,-14.5,-14.5,14.5); deck(b,m,14.5,-14.5,22,14.5); deck(b,m,-3.2,-14.5,3.2,-8.5); deck(b,m,-3.2,8.5,3.2,14.5)
    for s in(-1,1):
        b.gb(m['trim'],-3.2,uy-.6,s*14.5-.3,3.2,uy-.02,s*14.5+.3,.03); b.gb(m['trim'],s*14.5-.3,uy-.6,-2.45,s*14.5+.3,uy-.2,2.45,.03)   # flush where people walk: balconies and ramp tops
        for e in(-1,1): b.gb(m['trim'],min(e*3.2,e*14.8),uy-.6,s*14.5-.3,max(e*3.2,e*14.8),uy+.12,s*14.5+.3,.03); b.gb(m['trim'],s*14.5-.3,uy-.6,min(e*2.45,e*14.2),s*14.5+.3,uy+.12,max(e*2.45,e*14.2),.03)
        b.gb(m['cyan'],-14.0,uy-.22,s*14.19-.012,14.0,uy-.17,s*14.19+.012,0); b.gb(m['cyan'],s*14.19-.012,uy-.22,-14,s*14.19+.012,uy-.17,14,0)
        for e in(-1,1):
            rail(b,m,G(e*3.4,uy+.1,s*14.5),G(e*13.4,uy+.1,s*14.5)); rail(b,m,G(s*14.5,uy+.1,e*2.6),G(s*14.5,uy+.1,e*13.4)); rail(b,m,G(e*3.1,uy,s*8.8),G(e*3.1,uy,s*14.2))
            b.gb(m['trim'],e*1.1,uy,s*8.55-.15,e*3.2,uy+.95,s*8.55+.15,.04); b.gb(m['trimd'],e*1.25,uy+.2,s*8.55-.18,e*3.05,uy+.75,s*8.55+.18,.03)
            b.gb(m['trim'],e*3.0-.25,0,s*9.0-.25,e*3.0+.25,uy-.45,s*9.0+.25,.03); b.bar(m['trimd'],G(e*3,uy-1.6,s*9),G(e*1.6,uy-.5,s*9),.16)
        b.gb(m['trim'],-3.2,uy-.6,s*8.5-.08,3.2,uy+.03,s*8.5+.08,.02); b.gb(m['cyan'],-3,uy-.3,s*8.41-.01,3,uy-.25,s*8.41+.01,0)
        # brackets + support columns under gallery
        for k in range(-6,7):
            q=k*2.25
            if abs(q)>1: 
                for a_,c_ in((G(q,uy-1.7,s*15.6),G(q,uy-.55,s*14.4)),): b.bar(m['trimd'],a_,c_,.16,.12)
                if abs(q)>2.8: b.bar(m['trimd'],G(s*15.6,uy-1.7,q),G(s*14.4,uy-.55,q),.16,.12)
            b.gb(m['trimd'],q-.09,uy-.72,s*18-3.6,q+.09,uy-.45,s*18+3.6,.01); b.gb(m['trimd'],s*18-3.6,uy-.72,q-.09,s*18+3.6,uy-.45,q+.09,.01)
        for k in(-13.5,-6.75,6.75,13.5):
            for (x,z) in((k,s*15.7),(s*15.7,k)): b.gb(m['trim'],x-.28,0,z-.28,x+.28,uy-.45,z+.28,.03); b.gb(m['trimd'],x-.42,0,z-.42,x+.42,.35,z+.42,.03); b.gb(m['trimd'],x-.38,uy-.95,z-.38,x+.38,uy-.55,z+.38,.03)
        for k in(-10,-5,5,10): b.gb(m['white'],k-.55,uy-.60,s*17.6-.06,k+.55,uy-.56,s*17.6+.06,0); b.gb(m['trimd'],k-.65,uy-.57,s*17.6-.13,k+.65,uy-.5,s*17.6+.13,.01)
    # ramps east/west
    for s in(-1,1):
        b.prism(m['tread'],[(6.2,0),(14.5,uy),(14.5,uy-.35),(6.9,0)],(0,2.4,0),(s,0,0),(0,0,1),(0,-4.8,0),.01)
        for e in(-1,1):
            b.prism(m['trim'],[(6.0,-.02),(6.0,.22),(14.5,uy+.25),(14.5,uy-.55),(7.2,-.02)],(0,e*2.42,0),(s,0,0),(0,0,1),(0,e*.22,0),.02)
            b.prism(m['amber'],[(6.6,.28),(6.6,.33),(14.3,uy+.17),(14.3,uy+.12)],(0,e*2.40,0),(s,0,0),(0,0,1),(0,-e*.02,0),0)
            for k in range(4): x=8+k*1.9; b.gb(m['trimd'],s*x-.1,0,e*2.2-.1,s*x+.1,(x-6.2)*.506-.2,e*2.2+.1,.01)
    for x in(-11,11):
        for z in(-11,11):
            if pillars: pillar(b,m,x,z)
    # ---- overhead trusses + arched braces
    for r_ in(-11,0,11):
        b.truss(m,G(r_,12.95,-22),G(r_,12.95,22),1.3,1.25,20); b.truss(m,G(-22,12.95,r_),G(22,12.95,r_),1.3,1.25,20)
        if r_: b.gb(m['cyan'],r_-.08,12.26,-16,r_+.08,12.30,16,0)
    for s in(-1,1):
        for e in(-1,1):
            for t in(0,1):
                ap=archpts(9.9,4.2,16,7.9); pts=[(G(x,z,s*11) if t==0 else G(s*11,z,x)) for x,z in ap]
                if e>0: b.sweep(m['trim'],pts,[(-.26,-.30),(.26,-.30),(.26,.22),(-.26,.22)],.02,up=Y if t==0 else X); b.sweep(m['trimd'],[p-Z*.36 for p in pts],[(-.36,-.06),(.36,-.06),(.36,.06),(-.36,.06)],.01,up=Y if t==0 else X)
    # perimeter
    for i in range(4): wall_side(b,m,M.Rotation(rad(90*i),4,'Z'),i+3)
    # cover crates, jump pads
    for s in(-1,1):
        z=s*10; b.gb(m['trim'],-2.2,0,z-.6,2.2,1.5,z+.6,.05)
        for k in range(4): b.gb(m['trimd'],-2.05+k*1.05,.15,z-.66,-1.1+k*1.05,1.35,z+.66,.03)
        b.gb(m['amber'],-1.5,1.41,z-.675,1.5,1.46,z-.665,0); b.gb(m['amber'],-1.5,1.41,z+.665,1.5,1.46,z+.675,0); b.gb(m['trimd'],-2.25,1.5,z-.65,2.25,1.58,z+.65,.02)
        for e in(-1,1):
            c=G(e*5.4,0,s*10.8); T=lambda pr,mt,n=12,bev=.015: b.lathe(m[mt],c,c+Z,pr,n,bev)
            T([(1.5,0),(1.45,.12),(1.3,.24),(1.0,.24),(1.0,.12)],'trim',24); b.torus(m['cyanh'],c+Z*.22,Z,.9,.05); b.torus(m['cyan'],c+Z*.2,Z,.5,.03); T([(.95,.05),(.95,.14),(.3,.18)],'trimd',24)
            for k in range(8): b.push(M.Translation(c)@M.Rotation(rad(45*k),4,'Z')); b.box(m['trimd'],(1.32,0,.18),(.16,.14,.14),.02); b.pop()
    # rubble scatter near walls/pillars
    for k in range(420):
        cx,cz=RND.choice([(-8.6,-9),(9,-8.4),(-9,8.7),(8.5,9),(-6,-13),(6.8,13),(13,-12.8),(-13.2,12.6)]); r=abs(RND.gauss(0,1.25)); a=RND.random()*math.tau
        sz=RND.uniform(.02,.10)*(1.9-min(r,1.5)) if k%9 else RND.uniform(.12,.26)
        n=RND.randint(4,6); pts=[(sz*RND.uniform(.6,1.3)*math.cos(math.tau*i/n),sz*RND.uniform(.6,1.3)*math.sin(math.tau*i/n)) for i in range(n)]
        R=(M.Rotation(RND.random()*6,3,'Z')@M.Rotation(RND.gauss(0,.35),3,'X')); p=G(cx+r*math.cos(a),sz*.12,cz+r*math.sin(a))
        b.prism(m['stone' if k%3 else 'floor'],pts,p,R@X,R@Y,R@Z*sz*RND.uniform(.25,.7),sz*.05)
    # hanging cables
    for k in range(12):
        x=RND.uniform(-10,10); z=RND.uniform(-20,20); x2=x+RND.uniform(5,9)*RND.choice((-1,1)); b.cable(m['black'],[G(x,12.3,z),G((x+x2)/2,12.3-RND.uniform(1,2.6),z+RND.uniform(-1,1)),G(x2,12.3,z+RND.uniform(-2,2))],.03,6,10)
    # city
    if cityon:
        for k in range(70):
            a=math.tau*k/70+RND.uniform(-.04,.04); d=RND.uniform(48,150); w=RND.uniform(5,12); h=RND.uniform(22,70)*(.6+d/130); c=V((math.cos(a)*d,math.sin(a)*d,0))
            for t in range(3):
                f=1-.24*t; b.box(m['city'],c+Z*(h*(.5+.28*t)-10),(w*f*.7,w*f*.7,h*(.5+.10*t)),.2)
            b.box(m['trimd'],c+Z*(h*1.42),(.25,.25,h*.22),0)
            if k%3==0: b.box(m['neonr' if k%2 else 'neonb'],c*.93+Z*h*.8,(.35,.35,h*.12),0)
    b.done()
    if neons:
        n=A('neon')
        # north wall emblem, sign boards
        n.box(m['black'],G(5.25,7.6,-21.0),(2.9,.08,1.5),.03); valkyrie(n,m,M.Translation(G(5.25,7.45,-20.86)),1.12)
        for x,z,w in((-5.25,-20.9,2.6),): n.box(m['trimd'],G(x,6.9,z),(w,.10,.75),.03); n.box(m['holo'],G(x,6.9,z+.12),(w-.12,.01,.63),0)
        n.done()
        text('AETHER','Oxanium',1.05,m['white'],M.Translation(G(-5.25,6.9,-20.74))@M.Rotation(rad(90),4,'X'))
    if props:
        br=load_model('Barrel_01'); cr=load_model('old_military_crate')
        def floorplace(md,x,z,ry,s=1.,y=0.,only=None):
            for i,(me,mw) in enumerate(md.values()):
                if only is not None and i!=only: continue
                bb=[mw@v.co for v in me.vertices]; o=V(((min(p.x for p in bb)+max(p.x for p in bb))/2,(min(p.y for p in bb)+max(p.y for p in bb))/2,min(p.z for p in bb)))
                inst(me,M.Translation(G(x,y,z))@M.Rotation(rad(ry),4,'Z')@M.Scale(s,4)@M.Translation(-o)@mw)
        for x,z,r_ in((-13,-9.6,20),(-13.3,-8.7,80),(-12.5,-8.9,200),(13.1,9.2,40),(12.6,-12.9,10),(9.6,-13.5,140)): floorplace(br,x,z,r_,1.15)
        for x,z,r_,y in((-12.6,8.6,15,0),(-12.5,8.7,8,.36),(12.9,-9.3,70,0),(-6.3,-12.9,95,0)): floorplace(cr,x,z,r_,1.3,y,0)
    return m
def lights(mood='night',reactor_k=1.):
    k=reactor_k
    for y,e in((2.8,900),(6,1100),(9.2,800)): light('POINT',G(0,y,0),e*k,(.16,.55,1),.5)
    for x in(-11,11):
        for z in(-11,11):
            sx=-1 if x>0 else 1; sz=-1 if z>0 else 1
            light('POINT',G(x+sx*1.7,2.6,z),110,(1,.45,.14),.25); light('POINT',G(x,7.6,z+sz*1.7),130,(1,.45,.14),.3)
    for x in(-5.4,5.4):
        for z in(-10.8,10.8): light('POINT',G(x,.9,z),120,(.12,.6,1),.3)
    for s in(-1,1):
        for q in(-10,-5,5,10): light('SPOT',G(q,3.55,s*17.6),160,(.7,.85,1),.3,target=G(q,0,s*17.6),spot=130)
SPOTS=[((-8,11.8,-11),(-8,0,-13.3),2600,(.72,.86,1),26),((8,11.8,-11),(8,0,-13.3),2600,(.72,.86,1),26),((-8,11.8,11),(-8,0,13.3),2600,(.72,.86,1),26),((8,11.8,11),(8,0,13.3),2600,(.72,.86,1),26),
 ((-11,12.2,4),(-8.8,0,3.6),1900,(.62,.80,1),34),((11,12.2,-4),(8.8,0,-3.6),1900,(.62,.80,1),34),((-4,12.2,-17),(-3.2,0,-15.3),1900,(.62,.80,1),34),((5,12.2,17),(4,0,15.3),1900,(.62,.80,1),34)]
def spots():
    for p,t,e,c,a in SPOTS: light('SPOT',G(*p),e,c,.13,target=G(*t),spot=a,blend=.55)
def sky(moon=True):
    world('wasteland_clouds_puresky',.16,(.42,.62,1.1),rot=40,sat=.35)
    if moon: light('SUN',(0,0,50),1.6,(.48,.66,1),1.2,target=(-16,-24,0))
