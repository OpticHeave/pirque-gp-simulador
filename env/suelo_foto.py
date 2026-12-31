"""Rectifica el césped de la foto de delaCasa (iPhone 16 Pro Max, 24 mm eq., nublado) a vista cenital."""
import numpy as np, cv2, io
from PIL import Image, ImageCms
F='ref/foto_pista.jpg'
im=Image.open(F); prof=ImageCms.ImageCmsProfile(io.BytesIO(im.info['icc_profile'])); im=ImageCms.profileToProfile(im,prof,ImageCms.createProfile('sRGB'),outputMode='RGB'); A=np.asarray(im)
f=3900.; cx,cy=2856.,2142.; pitch=np.radians(3.1); h=1.5
def orto(x0,x1,y0,y1,mm):
    nx,ny=int((x1-x0)/mm*1000),int((y1-y0)/mm*1000); X,Y=np.meshgrid(x0+(np.arange(nx)+.5)*mm/1000,y1-(np.arange(ny)+.5)*mm/1000); zc=Y*np.cos(pitch)+h*np.sin(pitch); yc=h*np.cos(pitch)-Y*np.sin(pitch); u=cx+f*X/zc; v=cy+f*yc/zc
    return cv2.remap(A,u.astype(np.float32),v.astype(np.float32),cv2.INTER_AREA if False else cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
if __name__=='__main__':
    O=orto(-3.4,1.6,2.45,7.45,2.5); Image.fromarray(O).save('/home/claude/sim/env/tmp/orto.png'); print(O.shape); Image.fromarray(O).save('/tmp/orto.jpg',quality=88)
