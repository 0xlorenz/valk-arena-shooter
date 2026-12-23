import sys; sys.path.insert(0,'.')
from lib import *; import weapons as W
which,mode=sys.argv[1:3]; w,h,spp=map(int,sys.argv[3:6]); reset(); m=W.mats()
FN={'rl':W.rocket,'sr':W.shock,'fk':W.flak,'arm':W.gauntlet}
Y2Z=M.Rotation(rad(90),4,'X')
world('wasteland_clouds_puresky',.22,(.7,.85,1.2),sat=.3)
light('AREA',G(-1.2,1.6,.6),40,(1,.93,.85),1.2,target=G(0,0,-.3)); light('AREA',G(1.6,.9,-1.6),70,(.35,.6,1),.8,target=G(0,0,-.3)); light('AREA',G(-1.5,-.5,-1.5),25,(1,.45,.2),.6,target=G(0,0,-.3))
if mode=='side':
    FN[which](m).done(matrix=Y2Z); camera(G(-1.5,.55,-.85),G(0,0,-.27),40)
else:
    c=camera((0,0,1.6),(0,10,1.6),20); bpy.context.view_layer.update()
    pl=W.PLACE[which]
    FN[which](m).done(matrix=c.matrix_world@pl)
    if which in W.ARM: W.gauntlet(m).done(matrix=c.matrix_world@pl@W.ARM[which])
render(f'{OUT}/{mode}_{which}.exr',w,h,spp)
