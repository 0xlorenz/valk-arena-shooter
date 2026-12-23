import sys,numpy as np,bpy
from PIL import Image
def load(p):
    im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'; a=np.empty(im.size[0]*im.size[1]*4,'f'); im.pixels.foreach_get(a); return a.reshape(im.size[1],im.size[0],4)[::-1]
if __name__=='__main__':
    for p in sys.argv[2:]:
        x=np.clip(load(p)[...,:3],0,None)*float(sys.argv[1]); x=np.clip(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0,1)**(1/2.2)
        Image.fromarray((x*255).astype('u1')).save(p[:-3]+'jpg',quality=90)
