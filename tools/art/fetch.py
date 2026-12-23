import json,subprocess,os,sys
from concurrent.futures import ThreadPoolExecutor as P
R=sys.argv[1]
TEX="damaged_concrete_floor dark_brick_wall castle_brick_broken_06 stone_brick_wall_001 metal_plate metal_plate_02 rusty_metal_04 green_metal_rust rust_coarse_01 concrete_wall_008 rubble slab_tiles".split()
MOD="gothic_statue modular_industrial_pipes_01 caged_hanging_light industrial_wall_lamp namaqualand_rocks_01 old_military_crate Barrel_01 modular_airduct_circular_01".split()
HDR="wasteland_clouds_puresky qwantani_dusk_2_puresky".split()
def get(u,o=None):
    if o and os.path.exists(o) and os.path.getsize(o)>0: return
    if o: os.makedirs(os.path.dirname(o),exist_ok=True)
    r=subprocess.run(["curl","-sSfL","-m","100","--retry","2","-A","curl/8",u]+(["-o",o] if o else []),capture_output=True)
    if r.returncode: print("FAIL",u,r.stderr.decode()[:100])
    return r.stdout
def safe(root,p):
    q=os.path.realpath(os.path.join(root,p)); assert q.startswith(os.path.realpath(root)+os.sep); return q
def meta(k): return k,json.loads(get("https://api.polyhaven.com/files/"+k))
jobs=[]
with P(8) as ex:
    M=dict(ex.map(meta,TEX+MOD+HDR))
for k in TEX:
    m=M[k]
    for want,names in dict(diff=("Diffuse","diff","col_1","Color"),nor=("nor_gl",),rough=("Rough","rough"),ao=("AO","ao"),disp=("Displacement","disp")).items():
        for n in names:
            if n in m: jobs.append((m[n]["2k"]["jpg"]["url"],f"{R}/tex/{k}/{want}.jpg")); break
        else: print("no",want,"for",k,list(m))
for k in MOD:
    g=M[k]["gltf"]["2k"]["gltf"]; root=f"{R}/models/{k}"; os.makedirs(root,exist_ok=True)
    jobs.append((g["url"],f"{root}/{k}.gltf"))
    jobs+= [(v["url"],safe(root,p)) for p,v in g["include"].items()]
for k in HDR: jobs.append((M[k]["hdri"]["2k"]["hdr"]["url"],f"{R}/hdri/{k}.hdr"))
with P(10) as ex: list(ex.map(lambda j:get(*j),jobs))
print(len(jobs),"files")
