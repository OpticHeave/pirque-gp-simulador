"""Empaqueta las hojas: por capa, albedo sRGB + alfa y normal xy + oclusión, con la cadena de mips ya hecha (alfa = cobertura media real y color dilatado)."""
import numpy as np, cv2, json, sys, os
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,'/home/claude/sim/env'); from arboles import CELLS,PALMS
S='/home/claude/sim/assets/hojas/'; O='/home/claude/sim/assets/tex/'; os.makedirs(O,exist_ok=True)
def srgb(x): x=np.clip(x,0,1); return np.where(x<.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def rd(n,k): return cv2.imread(S+f'{n}_{k}.png',-1)[...,[2,1,0,3]].astype(np.float32)/65535
def dilate(c,a):
    """rellena el color de los píxeles vacíos con la media ponderada de los vecinos (pirámide)"""
    lv=[(c*a,a)]
    while min(lv[-1][1].shape[:2])>1: x,w=lv[-1]; h,v=x.shape[0]//2,x.shape[1]//2; lv.append((cv2.resize(x,(max(v,1),max(h,1)),interpolation=cv2.INTER_AREA).reshape(max(h,1),max(v,1),-1),cv2.resize(w,(max(v,1),max(h,1)),interpolation=cv2.INTER_AREA).reshape(max(h,1),max(v,1),1)))
    x,w=lv[-1]; f=x/np.maximum(w,1e-6)
    for x,w in lv[-2::-1]: f=cv2.resize(f,(x.shape[1],x.shape[0]),interpolation=cv2.INTER_LINEAR).reshape(x.shape); k=np.clip(w*4,0,1); f=np.where(w>1e-4,x/np.maximum(w,1e-6),f)*k+f*(1-k) if False else np.where(w>.02,x/np.maximum(w,1e-6),f)
    return f
# ajuste de color por celda, contrastado con las fotos del sitio (coníferas más oscuras y cálidas que lo modelado)
TONO={'popl0':(.72,.64,.74),'popl1':(.72,.64,.74),'palm0':(.68,.60,.76),'palm1':(.68,.60,.76),'cipr1':(.68,.50,.48),'cipr0':(.76,.62,.62),'abet0':(.68,.52,.38),'pino0':(.92,.74,.70),'euca0':(.72,.67,.62),'euca1':(.72,.67,.62),'broa0':(.92,.76,.80),'broa1':(.92,.76,.80),'ever0':(.74,.60,.62),'shru0':(.95,.80,.85),'shru2':(.95,.80,.85),'schi0':(.74,.66,.80),'cipm0':(.50,.44,.40),'pinc0':(.52,.45,.42),'pinp0':(.54,.46,.45),'zarz0':(.96,.90,.86),'quin0':(.46,.46,.50),'hier0':(.62,.62,.60),'hier1':(.62,.62,.60),'vara0':(1.147,1.218,1.28),'vara1':(1.147,1.218,1.28)}
# variación de brillo entre ramillas vecinas: de lejos, lo que se distingue de un pimiento son sus hilos, unos al sol y otros a la sombra
HEBRAS={'schi0':(.42,9,70)}
# una ramita real tiene varias capas de hojas: el alfa de los mips se densifica como si se viesen CAPAS superpuestas
CAPAS={'cipm0':1.6,'pinc0':1.9,'pinp0':1.9,'zarz0':1.3,'vara0':1.0,'vara1':1.0,'pino0':2.2,'abet0':2.1,'cipr0':1.9,'cipr1':1.6,'euca0':1.7,'euca1':1.7,'schi0':1.7,'popl0':1.8,'popl1':1.8,'broa0':1.9,'broa1':1.9,'ever0':1.9,'oliv0':1.8,'rama0':1.15,'rama1':1.15,'mato0':1.3,'palm0':1.35,'palm1':1.35,'seca0':1.3}
def one(n):
    A=rd(n,'alb'); N=rd(n,'nor'); O_=rd(n,'ao'); a=A[...,3:]; un=lambda X:X[...,:3]/np.maximum(X[...,3:],1e-4)*(X[...,3:]>1e-4)
    # Blender guarda el color premultiplicado convertido a "straight" en PNG: ya viene sin premultiplicar
    c=dilate(A[...,:3]*np.array(TONO.get(n,(1,1,1)),np.float32),a); nn=dilate(N[...,:3],a); ao=dilate(O_[...,:1],a); H,W=a.shape[:2]
    if n in HEBRAS: k,sx,sy=HEBRAS[n]; z=np.random.default_rng(5).normal(0,1,(H,W)).astype(np.float32); z=cv2.GaussianBlur(z,(0,0),sx,sigmaY=sy); z/=z.std(); d=cv2.GaussianBlur(a[...,0],(0,0),10); c=c*np.exp(k*z-.9*(d-d[a[...,0]>.5].mean()))[...,None]
    canA=np.zeros((H+H//2,W,4),np.uint8); canB=np.zeros((H+H//2,W,3),np.uint8); cov=np.mean(a>.5); x=0;y=0; ca,cc,cn,co=a,c,nn,ao; lv=0; h,w=H,W; X=0
    while True:
        al=ca if lv==0 else 1-(1-np.clip(ca,0,1))**(1+(CAPAS.get(n,1.6)-1)*min(1,lv/2))
        nv=cn*2-1; nv=nv/np.maximum(np.linalg.norm(nv,axis=-1,keepdims=True),1e-4); pA=np.dstack([srgb(cc),al]); pB=np.dstack([nv[...,:2]*.5+.5,co]); ox,oy=(0,0) if lv==0 else (X,H); canA[oy:oy+h,ox:ox+w]=np.round(pA*255); canB[oy:oy+h,ox:ox+w]=np.round(np.clip(pB,0,1)*255)
        if lv>0: X+=w
        if h<=4 or w<=4: break
        lv+=1; nh,nw=h//2,w//2; rs=lambda z:cv2.resize(z,(nw,nh),interpolation=cv2.INTER_AREA).reshape(nh,nw,-1); w2=rs(ca); cc=np.where(w2>1e-3,rs(cc*ca)/np.maximum(w2,1e-3),rs(cc)); cn=np.where(w2>1e-3,rs(cn*ca)/np.maximum(w2,1e-3),rs(cn)); co=np.where(w2>1e-3,rs(co*ca)/np.maximum(w2,1e-3),rs(co)); ca=w2; h,w=nh,nw
    Image.fromarray(canA,'RGBA').save(O+f'h_{n}_a.webp',quality=88,method=6,exact=True); Image.fromarray(canB,'RGB').save(O+f'h_{n}_n.webp',quality=88,method=6); return n,round(float(cov),3),lv+1,os.path.getsize(O+f'h_{n}_a.webp')//1024,os.path.getsize(O+f'h_{n}_n.webp')//1024
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one,sys.argv[1:] or CELLS+PALMS): print(*r)
