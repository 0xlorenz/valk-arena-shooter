from lib import *
def fm():
    return dict(vh=emit('f_vh',(.50,.28,1),42),v=emit('f_v',(.40,.14,1),30),vs=glow('f_vs',(.34,.08,1),4,1.5),vs2=glow('f_vs2',(.50,.18,1),7,1.0),
      oh=emit('f_oh',(1,.55,.18),90),o=emit('f_o',(1,.22,.03),30),os=glow('f_os',(1,.20,.03),10,.9),oc=glow('f_oc',(1,.50,.14),40,.5),b=emit('f_b',(.25,.6,1),70),bs=glow('f_bs',(.12,.45,1),12,1.),
      hot=emit('f_hot',(1,.38,.07),60),smoke=smoke())
def smoke():
    t=NT('f_smoke'); d=t.n('ShaderNodeEmission'); d.inputs[0].default_value=C(.20,.19,.20); d.inputs[1].default_value=.35; tr=t.n('ShaderNodeBsdfTransparent'); lw=t.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    f=t.math('POWER',t.math('SUBTRACT',1.,lw.outputs['Facing']),1.7); a=t.math('MULTIPLY',f,t.ramp(t.noise(t.coord(4.),1.,6,.7,.6),.38,.68,0,.65))
    x=t.n('ShaderNodeMixShader'); t.l(a,x.inputs[0]); t.l(tr.outputs[0],x.inputs[1]); t.l(d.outputs[0],x.inputs[2]); t.l(x.outputs[0],t.out.inputs[0]); MATS['f_smoke']=t.m; return t.m
def blob(b,mat,c,r,seed,amp=.25,n=40,k=26):
    from mathutils import noise
    c=V(c); vs=[];fs=[]
    for i in range(k+1):
        for j in range(n):
            a=math.pi*i/k; q=math.tau*j/n; d=V((math.sin(a)*math.cos(q),math.sin(a)*math.sin(q),math.cos(a))); f=1+amp*noise.fractal(d*1.7+V((seed*7.3,0,0)),1,2,4); vs.append(c+d*r*f)
    for i in range(k):
        for j in range(n): q=(j+1)%n; fs.append((i*n+j,i*n+q,(i+1)*n+q,(i+1)*n+j))
    b.add(mat,vs,fs)
def streak(b,mat,p,q,r): b.lathe(mat,p,q,[(r*.15,0),(r,(V(q)-V(p)).length*.75),(r*.3,(V(q)-V(p)).length)],6)
def sparks(b,mat,c,n,r0,r1,w,seed,bias=V((0,0,.25)),L=(.15,.6)):
    r=random.Random(seed)
    for _ in range(n):
        d=(V([r.gauss(0,1) for _ in range(3)]).normalized()+bias).normalized(); s=r.uniform(r0,r1); l=r.uniform(*L); streak(b,mat,V(c)+d*s,V(c)+d*(s+l),w*r.uniform(.5,1.3))
def arcs(b,mat,c,n,r0,r1,w,seed,amp=.3):
    r=random.Random(seed)
    for _ in range(n):
        d=V([r.gauss(0,1) for _ in range(3)]).normalized(); b.sweep(mat,lightning(V(c)+d*r0,V(c)+d*r.uniform(r0*1.4,r1),amp,r.random()),[(w*math.cos(q),w*math.sin(q)) for q in(0,2.1,4.2)])
def combo(m,c,R=1.6,seed=3):
    b=B('combo'); c=V(c); blob(b,m['vh'],c,R*.20,seed,.3); blob(b,m['vs2'],c,R*.48,seed+1,.45); blob(b,m['vs'],c,R*.85,seed+2,.25); blob(b,m['vs'],c,R*1.15,seed+3,.12)
    ax=V((.25,-.2,1)); b.torus(m['v'],c,ax,R*1.45,.018,96,6); b.lathe(m['vs'],c-ax.normalized()*.05,c+ax,[(R*.9,.05),(R*1.45,.0),(R*1.47,.05),(R*1.45,.10),(R*.9,.05)],64)
    arcs(b,m['vh'],c,16,R*.3,R*1.6,.013,seed,.28); sparks(b,m['v'],c,120,R*.7,R*2.2,.013,seed,L=(.1,.45)); b.done()
    light('POINT',c,1300,(.45,.2,1),.5)
def beam(m,p,q):
    b=B('beam'); p,q=V(p),V(q); L=(q-p).length; b.cyl(m['vh'],p,q,.012,None,8,0); d=(q-p)/L; u,s,_=frame(p,q,Z if abs(d.z)<.9 else V((1,0,0)))
    for ph in(0,math.pi): b.sweep(m['v'],[p+d*L*i/260+(u*math.cos(i*.42+ph)+s*math.sin(i*.42+ph))*(.06+.02*math.sin(i*.9)) for i in range(261)],[(.006*math.cos(k),.006*math.sin(k)) for k in(0,2.1,4.2)])
    for i in range(int(L/.8)): b.torus(m['v'],p+d*(.8*i+.6),d,.10,.006,20,6)
    b.done()
Z=V((0,0,1))
def explosion(m,c,R=1.2,seed=5,e=2600):
    b=B('exp'); c=V(c); r=random.Random(seed); blob(b,m['oh'],c,R*.28,seed,.7)
    for i in range(9): d=V([r.gauss(0,1) for _ in range(3)]).normalized()*R*r.uniform(.25,.7); blob(b,m['oc'] if i<5 else m['os'],c+d,R*r.uniform(.3,.6),seed+i,.6)
    for i in range(12): d=V([r.gauss(0,1) for _ in range(3)]).normalized()*R*r.uniform(.8,1.3); blob(b,m['smoke'],c+d+Z*.2,R*r.uniform(.45,.8),seed+20+i,.5)
    sparks(b,m['hot'],c,170,R*.5,R*2.6,.013,seed,L=(.12,.6)); b.done(); light('POINT',c+Z*.3,e,(1,.42,.12),.5)
def rocketshot(m,p,d,trail=7.,seed=1):
    p=V(p); d=V(d).normalized(); b=B('rk',up=Z); r=random.Random(seed)
    b.lathe(MATS['w_red'] if 'w_red' in MATS else m['o'],p,p+d,[(.05,-.42),(.062,-.40),(.062,-.08),(.045,.02),(.012,.09)],20); b.cyl(m['oh'],p-d*.46,p-d*.42,.05,None,16,0)
    b.lathe(m['oh'],p-d*.44,p-d*2,[(.055,0),(.05,.15),(.02,.5),(.002,.8)],14); b.lathe(m['oc'],p-d*.42,p-d*2,[(.10,0),(.13,.2),(.09,.8),(.02,1.5)],18)
    for i in range(int(trail*3.2)): t=.9+i*.31; blob(b,m['smoke'],p-d*t+V([r.gauss(0,.05) for _ in range(3)]),.12+.028*i,seed+i,.5,20,12)
    sparks(b,m['hot'],p-d*.7,30,.1,.9,.008,seed,-d*2.,(.05,.25)); b.done(); light('POINT',p-d*.7,500,(1,.45,.14),.15)
def flash(m,T,kind):
    """muzzle flash in weapon-local space (forward -z)"""
    b=B('mf'); k={'o':('oh','oc','hot'),'v':('vh','vs2','v')}[kind]; r=random.Random(4); blob(b,m[k[0]],(0,0,-.04),.024,2,.6,20,12); blob(b,m[k[1]],(0,0,-.07),.062,3,.8)
    for i in range(7): a=math.tau*i/7+r.random()*.4; d=V((math.cos(a)*.8,math.sin(a)*.8,-1.)).normalized(); b.lathe(m[k[1]],V((0,0,0)),d,[(.014,0),(.024,.05),(.010,r.uniform(.10,.2)),(.001,.25)],14)
    sparks(b,m[k[2]],(0,0,-.05),26,.06,.35,.002,8,V((0,0,-1.3)),(.03,.16)); b.done(matrix=T)
