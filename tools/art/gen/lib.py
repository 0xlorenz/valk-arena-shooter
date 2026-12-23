import bpy, math, random, os
from mathutils import Vector as V, Matrix as M
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PH=ROOT+'/ph'; OUT=ROOT+'/gen/out'
rad=math.radians
LOD=dict(minbev=0.,seg=None)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.use_scripts_auto_execute=False
    MATS.clear()

# ---------------------------------------------------------------- materials
MATS={}
class NT:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree
        s.t.nodes.clear(); s.out=s.n('ShaderNodeOutputMaterial')
    def n(s,k,**kw):
        x=s.t.nodes.new(k)
        for a,b in kw.items(): setattr(x,a,b)
        return x
    def l(s,a,b): s.t.links.new(a,b)
    def set(s,sock,v):
        if hasattr(v,'is_output'): s.l(v,sock)
        else: sock.default_value=v
    def math(s,op,a,b=0.,c=None,clamp=False):
        x=s.n('ShaderNodeMath',operation=op,use_clamp=clamp); s.set(x.inputs[0],a); s.set(x.inputs[1],b)
        if c is not None: s.set(x.inputs[2],c)
        return x.outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        x=s.n('ShaderNodeMix',data_type='RGBA',blend_type=blend,clamp_factor=True)
        s.set(x.inputs[0],f); s.set(x.inputs[6],a); s.set(x.inputs[7],b); return x.outputs[2]
    def fmix(s,f,a,b):
        x=s.n('ShaderNodeMix',data_type='FLOAT'); s.set(x.inputs[0],f); s.set(x.inputs[2],a); s.set(x.inputs[3],b); return x.outputs[0]
    def ramp(s,v,lo,hi,a=0.,b=1.):
        x=s.n('ShaderNodeMapRange',clamp=True,interpolation_type='SMOOTHSTEP'); s.set(x.inputs[0],v)
        for i,q in zip((1,2,3,4),(lo,hi,a,b)): x.inputs[i].default_value=q
        return x.outputs[0]
    def noise(s,vec,scale,detail=4,rough=.6,dist=0):
        x=s.n('ShaderNodeTexNoise'); s.l(vec,x.inputs['Vector'])
        x.inputs['Scale'].default_value=scale; x.inputs['Detail'].default_value=detail
        x.inputs['Roughness'].default_value=rough; x.inputs['Distortion'].default_value=dist
        return x.outputs[0]
    def coord(s,scale=1.):
        c=s.n('ShaderNodeTexCoord'); m=s.n('ShaderNodeMapping'); s.l(c.outputs['Object'],m.inputs[0])
        m.inputs['Scale'].default_value=(scale,)*3 if not isinstance(scale,tuple) else scale
        return m.outputs[0]
    def img(s,path,vec,color=True):
        im=bpy.data.images.load(path,check_existing=True)
        if not color: im.colorspace_settings.name='Non-Color'
        x=s.n('ShaderNodeTexImage',image=im,projection='BOX',projection_blend=.25); s.l(vec,x.inputs[0]); return x.outputs[0]
def C(r,g=None,b=None):
    if g is None: g=b=r
    return (r,g,b,1)

def pbr(name,tex,scale=.5,tint=(1,1,1),val=1.,sat=1.,metal=0.,rough=(.0,1.),bump=.02,
        wear=None,grime=.0,streak=0.,wet=0.,paint=None,ao=0.,chip=.5,coat=0.):
    """tex: polyhaven set, box-projected. wear=(rgb,radius,amount). paint=rgb -> chipped paint over metal."""
    if name in MATS: return MATS[name]
    t=NT(name); vec=t.coord(scale); obj=t.coord(1.)
    d=f'{PH}/tex/{tex}'
    col=t.img(d+'/diff.jpg',vec); ro=t.img(d+'/rough.jpg',vec,False); h=t.img(d+'/disp.jpg',vec,False)
    hs=t.n('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=sat; hs.inputs['Value'].default_value=val
    t.l(col,hs.inputs['Color']); col=t.mix(1.,hs.outputs[0],C(*tint),'MULTIPLY')
    ro=t.ramp(ro,0,1,*rough); met=metal
    geo=t.n('ShaderNodeNewGeometry')
    if paint:
        lum=t.n('ShaderNodeRGBToBW'); t.l(col,lum.inputs[0])
        v=t.ramp(lum.outputs[0],0,.5,.65,1.25)
        pc=t.mix(1.,C(*paint),v,'MULTIPLY')
        big=t.noise(obj,9,5,.65); fine=t.noise(obj,60,4,.7)
        pc=t.mix(t.ramp(big,.35,.75,0,.55),pc,C(*[q*.35 for q in paint]))
        steel=t.mix(fine,C(.28),C(.6))
        nm=t.math('ADD',t.math('MULTIPLY',big,.55),t.math('MULTIPLY',fine,.45))
        chips=t.ramp(nm,.675-.10*chip,.70-.10*chip)
        col=t.mix(chips,pc,steel); met=chips; ro=t.fmix(chips,t.ramp(fine,.2,.8,.28,.5),.32)
        paintmask=chips
    if grime:
        g=t.noise(obj,.55 if not paint else 5,6,.68,.4)
        col=t.mix(t.ramp(g,.38,.72,0,grime),col,C(.012,.011,.010))
    if streak:
        s=t.noise(t.coord((2.6,2.6,.12)),1.,5,.7)
        col=t.mix(t.ramp(s,.45,.75,0,streak),col,C(.01,.009,.008)); 
    if ao:
        a=t.n('ShaderNodeAmbientOcclusion',samples=4); a.inputs['Distance'].default_value=ao
        k=t.ramp(a.outputs['AO'],.25,.95,.0,1.)
        col=t.mix(k,t.mix(1.,col,C(.16,.13,.10),'MULTIPLY'),col); ro=t.fmix(k,.8,ro)
    if wear:
        bv=t.n('ShaderNodeBevel',samples=4); bv.inputs[0].default_value=wear[1]
        dp=t.n('ShaderNodeVectorMath',operation='DOT_PRODUCT'); t.l(bv.outputs[0],dp.inputs[0]); t.l(geo.outputs['Normal'],dp.inputs[1])
        e=t.math('SUBTRACT',1.,dp.outputs['Value'])
        nz=t.noise(obj,.9/wear[1]*.35,4,.7)
        e=t.math('MULTIPLY',e,t.ramp(nz,.3,.7,.1,2.4))
        e=t.ramp(e,.02,.10,0,wear[2])
        col=t.mix(e,col,C(*wear[0])); met=t.fmix(e,met,1.); ro=t.fmix(e,ro,.25)
    bstr=.8
    if wet:
        w=t.noise(obj,.23,5,.55,.3); w=t.ramp(w,.50,.60,0,wet)
        # puddles settle in low spots
        w=t.math('MULTIPLY',w,t.ramp(h,.75,.45,.25,1.),clamp=True)
        col=t.mix(w,col,t.mix(1.,col,C(.32,.34,.38),'MULTIPLY')); ro=t.fmix(w,ro,.035)
        bstr=t.fmix(w,.9,.04)
    bs=t.n('ShaderNodeBsdfPrincipled')
    bp=t.n('ShaderNodeBump'); bp.inputs['Distance'].default_value=bump; t.set(bp.inputs['Strength'],bstr)
    t.l(h,bp.inputs['Height']); t.l(bp.outputs[0],bs.inputs['Normal'])
    t.set(bs.inputs['Base Color'],col); t.set(bs.inputs['Metallic'],met); t.set(bs.inputs['Roughness'],ro)
    if coat: bs.inputs['Coat Weight'].default_value=coat; bs.inputs['Coat Roughness'].default_value=.15
    t.l(bs.outputs[0],t.out.inputs[0]); MATS[name]=t.m; return t.m

def emit(name,col,strength,flick=0.,scale=6.):
    if name in MATS: return MATS[name]
    t=NT(name); e=t.n('ShaderNodeEmission'); e.inputs[0].default_value=C(*col)
    if flick:
        n=t.noise(t.coord(scale),1.,4,.7); t.set(e.inputs[1],t.ramp(n,.35,.7,strength*(1-flick),strength))
    else: e.inputs[1].default_value=strength
    t.l(e.outputs[0],t.out.inputs[0]); MATS[name]=t.m; return t.m
def glow(name,col,strength,power=2.):
    """additive soft-edged shell (energy fields)"""
    if name in MATS: return MATS[name]
    t=NT(name); e=t.n('ShaderNodeEmission'); e.inputs[0].default_value=C(*col)
    lw=t.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    f=t.math('POWER',t.math('SUBTRACT',1.,lw.outputs['Facing']),power)
    n=t.noise(t.coord(5.),1.,5,.7,.8)
    t.set(e.inputs[1],t.math('MULTIPLY',t.math('MULTIPLY',f,strength),t.ramp(n,.35,.7,.15,1.)))
    tr=t.n('ShaderNodeBsdfTransparent'); a=t.n('ShaderNodeAddShader'); t.l(e.outputs[0],a.inputs[0]); t.l(tr.outputs[0],a.inputs[1])
    t.l(a.outputs[0],t.out.inputs[0]); MATS[name]=t.m; return t.m
def plain(name,col,metal=0.,rough=.5):
    if name in MATS: return MATS[name]
    t=NT(name); b=t.n('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value=C(*col)
    b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    t.l(b.outputs[0],t.out.inputs[0]); MATS[name]=t.m; return t.m

# ---------------------------------------------------------------- geometry
def frame(p0,p1,up=V((0,1,0))):
    w=(p1-p0).normalized(); u=up-w*up.dot(w)
    if u.length<1e-3: u=V((1,0,0))-w*w.x
    if u.length<1e-3: u=V((0,0,1))-w*w.z
    u.normalize(); return u,w.cross(u),w   # up, side, axis
class B:
    def __init__(s,name,up=V((0,1,0))):
        s.name=name; s.g={}; s.T=[M()]; s.up=up
    def push(s,m): s.T.append(s.T[-1]@m)
    def pop(s): s.T.pop()
    def add(s,mat,vs,fs,bev=0.,seg=2):
        bev=0. if bev<LOD['minbev'] else bev; k=(mat.name,round(bev,5),LOD['seg'] or seg); a,b=s.g.setdefault(k,([],[])); o=len(a); T=s.T[-1]
        a.extend((T@V(v))[:] for v in vs); b.extend([tuple(i+o for i in f) for f in fs])
    def box(s,mat,c,h,bev=.004,rot=None,taper=(1,1)):
        c=V(c); R=rot or M(); vs=[]
        for z in(-1,1):
            for y in(-1,1):
                for x in(-1,1):
                    k=taper if y>0 else(1,1)
                    vs.append(c+(R@V((x*h[0]*k[0],y*h[1],z*h[2]*k[1]))))
        s.add(mat,vs,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],bev)
    def prism(s,mat,pts,o,u,v,w,bev=.003):
        """polygon pts (a,b) in plane o+a*u+b*v extruded by vector w"""
        o,u,v,w=map(V,(o,u,v,w)); n=len(pts)
        ar=sum(pts[i][0]*pts[(i+1)%n][1]-pts[(i+1)%n][0]*pts[i][1] for i in range(n))
        if (ar>0)!=(u.cross(v).dot(w)>0): pts=pts[::-1]
        vs=[o+u*a+v*b for a,b in pts]+[o+u*a+v*b+w for a,b in pts]
        s.add(mat,vs,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],bev)
    def side(s,mat,pts,x0,x1,bev=.003):
        "gun side profile: pts (forward,up), extruded x0..x1"
        s.prism(mat,pts,(x0,0,0),(0,0,-1),(0,1,0),(x1-x0,0,0),bev)
    def sides(s,mat,pts,x0,x1,bev=.003):
        s.side(mat,pts,x0,x1,bev); s.side(mat,pts,-x1,-x0,bev)
    def lathe(s,mat,p0,p1,prof,n=32,bev=0.,closed=False,a0=0.):
        """prof [(r,t)] with t in metres along p0->p1 axis"""
        p0,p1=V(p0),V(p1); u,r,w=frame(p0,p1,s.up); vs=[]; fs=[]; m=len(prof)
        for R,t in prof:
            for i in range(n):
                a=a0+math.tau*i/n; vs.append(p0+w*t+(u*math.cos(a)+r*math.sin(a))*max(R,1e-5))
        for j in range(m if closed else m-1):
            k=(j+1)%m
            for i in range(n): q=(i+1)%n; fs.append((j*n+i,j*n+q,k*n+q,k*n+i))
        if not closed: fs+=[tuple(range(n))[::-1],tuple(range((m-1)*n,m*n))]
        s.add(mat,vs,fs,bev)
    def cyl(s,mat,p0,p1,r,r1=None,n=24,bev=.003):
        L=(V(p1)-V(p0)).length; s.lathe(mat,p0,p1,[(r,0),(r if r1 is None else r1,L)],n,bev)
    def ring(s,mat,c,axis,R,w,h,n=48,bev=.002):
        c=V(c); a=V(axis).normalized(); s.lathe(mat,c-a*h/2,c+a*h/2,[(R-w/2,0),(R+w/2,0),(R+w/2,h),(R-w/2,h)],n,bev,True)
    def torus(s,mat,c,axis,R,r,n=48,m=10):
        c=V(c);a=V(axis).normalized(); s.lathe(mat,c,c+a,[(R+r*math.cos(math.tau*i/m),r*math.sin(math.tau*i/m)) for i in range(m)],n,0,True)
    def arc(s,mat,p0,p1,ri,ro,a0,a1,n=12,bev=.003,ri1=None,ro1=None):
        """curved armour plate; angles in degrees from up"""
        p0,p1=V(p0),V(p1); u,r,w=frame(p0,p1,s.up); vs=[]; fs=[]; ri1=ri if ri1 is None else ri1; ro1=ro if ro1 is None else ro1
        for i in range(n+1):
            a=rad(a0+(a1-a0)*i/n); d=u*math.cos(a)+r*math.sin(a)
            vs+=[p0+d*ri,p0+d*ro,p1+d*ro1,p1+d*ri1]
        for i in range(n):
            o=i*4
            for k in range(4): j=(k+1)%4; fs.append((o+k,o+j,o+4+j,o+4+k))
        fs+=[(3,2,1,0),(n*4,n*4+1,n*4+2,n*4+3)]
        s.add(mat,vs,fs,bev)
    def bolt(s,mat,p,nrm,r=.005,h=.004,n=6):
        p=V(p); nrm=V(nrm).normalized(); s.cyl(mat,p-nrm*h,p+nrm*h,r,r*.85,n,.0006)
    def sweep(s,mat,pts,prof,bev=0.,up=None,close=False):
        pts=[V(p) for p in pts]; vs=[];fs=[];m=len(prof); n=len(pts); pu=V(up or s.up)
        for i,p in enumerate(pts):
            a=pts[max(i-1,0)] if not close else pts[i-1]; b=pts[min(i+1,n-1)] if not close else pts[(i+1)%n]
            u,r,w=frame(a,b,pu); 
            if not up: pu=u
            vs+=[p+u*y+r*x for x,y in prof]
        for i in range(n if close else n-1):
            j=(i+1)%n
            for k in range(m): q=(k+1)%m; fs.append((i*m+k,i*m+q,j*m+q,j*m+k))
        if not close: fs+=[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))]
        s.add(mat,vs,fs,bev)
    def cable(s,mat,ctrl,r=.006,n=10,res=14):
        s.sweep(mat,spline(ctrl,res),[(r*math.cos(math.tau*i/n),r*math.sin(math.tau*i/n)) for i in range(n)])
    def done(s,parent=None,matrix=None):
        obs=[]
        for (mn,bev,seg),(vs,fs) in s.g.items():
            me=bpy.data.meshes.new(s.name+'_'+mn); me.from_pydata(vs,[],fs); me.validate()
            import bmesh
            bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
            me.materials.append(MATS[mn]); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
            o=bpy.data.objects.new(me.name,me); bpy.context.scene.collection.objects.link(o)
            if bev>0:
                md=o.modifiers.new('b','BEVEL'); md.width=bev; md.segments=seg; md.limit_method='ANGLE'; md.angle_limit=rad(32); md.harden_normals=True; md.use_clamp_overlap=True; o['bev']=1
            else: me.set_sharp_from_angle(angle=rad(35))
            if matrix is not None: o.matrix_world=matrix
            obs.append(o)
        return obs
def spline(c,res=14):
    c=[V(p) for p in c]; c=[c[0]*2-c[1]]+c+[c[-1]*2-c[-2]]; out=[]
    for i in range(1,len(c)-2):
        a,b,d,e=c[i-1:i+3]
        for k in range(res):
            t=k/res; out.append(.5*((2*b)+(d-a)*t+(2*a-5*b+4*d-e)*t*t+(3*b-a-3*d+e)*t**3))
    out.append(c[-2]); return out
def lightning(p0,p1,amp,seed,depth=6):
    r=random.Random(seed); pts=[V(p0),V(p1)]
    for d in range(depth):
        q=[pts[0]]
        for a,b in zip(pts,pts[1:]):
            q+=[(a+b)/2+V([r.gauss(0,1) for _ in range(3)])*amp/(1.75**d),b]
        pts=q
    return pts

# ---------------------------------------------------------------- scene helpers
def G(x,y,z): return V((x,-z,y))    # game (Y-up) -> blender (Z-up)
def light(kind,loc,energy,color,size=.2,rot=None,target=None,spot=60,blend=.4,parent=None):
    d=bpy.data.lights.new(kind,kind); d.energy=energy; d.color=color
    if kind=='SPOT': d.spot_size=rad(spot); d.spot_blend=blend; d.shadow_soft_size=size
    elif kind=='AREA': d.size=size
    elif kind=='SUN': d.angle=rad(size)
    else: d.shadow_soft_size=size
    o=bpy.data.objects.new(kind,d); bpy.context.scene.collection.objects.link(o); o.location=loc
    if target is not None: o.rotation_mode='QUATERNION'; o.rotation_quaternion=(V(target)-V(loc)).to_track_quat('-Z','Y')
    return o
def camera(loc,target,lens=20,roll=0.):
    c=bpy.data.cameras.new('cam'); c.lens=lens; c.clip_start=.01; c.clip_end=2000
    o=bpy.data.objects.new('cam',c); bpy.context.scene.collection.objects.link(o)
    q=(V(target)-V(loc)).to_track_quat('-Z','Y'); o.matrix_world=M.Translation(V(loc))@q.to_matrix().to_4x4()@M.Rotation(rad(roll),4,'Z')
    bpy.context.scene.camera=o; return o
def load_model(k):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{PH}/models/{k}/{k}.gltf')
    obs=[o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    out={}
    for o in obs:
        if o.type=='MESH': out[o.name]=(o.data,o.matrix_world.copy())
    for o in obs: bpy.data.objects.remove(o)
    return out
def inst(me,mat):
    o=bpy.data.objects.new(me.name,me); bpy.context.scene.collection.objects.link(o); o.matrix_world=mat; return o
def world(hdr,strength,tint,rot=0.,sat=1.):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; t=w.node_tree; t.nodes.clear()
    o=t.nodes.new('ShaderNodeOutputWorld'); b=t.nodes.new('ShaderNodeBackground'); e=t.nodes.new('ShaderNodeTexEnvironment')
    e.image=bpy.data.images.load(f'{PH}/hdri/{hdr}.hdr'); m=t.nodes.new('ShaderNodeMapping'); c=t.nodes.new('ShaderNodeTexCoord')
    m.inputs['Rotation'].default_value=(0,0,rad(rot)); t.links.new(c.outputs['Generated'],m.inputs[0]); t.links.new(m.outputs[0],e.inputs[0])
    h=t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=sat; t.links.new(e.outputs[0],h.inputs['Color'])
    x=t.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=C(*tint)
    t.links.new(h.outputs[0],x.inputs[6]); t.links.new(x.outputs[2],b.inputs[0]); b.inputs[1].default_value=strength; t.links.new(b.outputs[0],o.inputs[0])
def fog(lo,hi,density,color=(1,1,1),aniso=.35):
    t=NT('fog'); v=t.n('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value=C(*color); v.inputs['Density'].default_value=density; v.inputs['Anisotropy'].default_value=aniso
    t.l(v.outputs[0],t.out.inputs['Volume']); MATS['fog']=t.m
    b=B('fog'); lo,hi=V(lo),V(hi); b.box(t.m,(lo+hi)/2,(hi-lo)/2,0); return b.done()
def render(path,w=1920,h=1080,spp=128,transparent=False,vol=True):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=spp; s.render.threads_mode='FIXED'; s.render.threads=int(os.environ.get('RT','12')); c.use_adaptive_sampling=True; c.adaptive_threshold=.02
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=6; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=2; c.volume_bounces=0; c.transparent_max_bounces=12
    c.sample_clamp_indirect=4; c.sample_clamp_direct=0; c.caustics_reflective=False; c.caustics_refractive=False
    s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100; s.render.film_transparent=transparent
    s.render.use_persistent_data=False; s.view_settings.view_transform='Raw'
    s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_depth='16'; s.render.image_settings.color_mode='RGBA'
    s.render.filepath=path; bpy.ops.render.render(write_still=True)
