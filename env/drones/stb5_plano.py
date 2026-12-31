"""Contornos del STB5 (mm, x delante, y izquierda) sacados del plano de la hoja del fabricante que delaCasa guarda en STB5/STB5-POST.webp"""
import numpy as np, cv2, json, sys
from PIL import Image
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely.affinity import scale as esc
im=np.array(Image.open('ref/STB5-POST.webp').convert('RGB')); y0=int(8601*.75+300*2.857); A=im[y0:y0+620,40:620]; B=im[y0:y0+620,590:1180]
S=6; E=3.4655*S
def tinta(q):
    g=cv2.cvtColor(q,cv2.COLOR_RGB2GRAY); nar=(q[...,0].astype(int)-q[...,2]>60); g=np.where(nar,255,g).astype(np.uint8); return cv2.resize(g,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
gA,gB=tinta(A),tinta(B)
def region(g,px,um=150):
    """zona blanca cerrada por líneas alrededor de px (píxel del recorte sin ampliar)"""
    m=(g<um).astype(np.uint8); f=np.zeros((m.shape[0]+2,m.shape[1]+2),np.uint8); f[1:-1,1:-1]=m; q=(int(px[0]*S+S/2),int(px[1]*S+S/2)); assert m[q[1],q[0]]==0,px; w=np.zeros_like(g); cv2.floodFill(w,f,q,1); return w
def poli(w,cx,cy,hueco=1.,tol=.10,crece=.2):
    c,h=cv2.findContours(w,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); o=[]
    for i,k in enumerate(c):
        if h[0][i][3]>=0 or cv2.contourArea(k)<200: continue
        mm=lambda k: [((cy*S-p[0][1])/E,(cx*S-p[0][0])/E) for p in k]
        ints=[mm(c[j]) for j in range(len(c)) if h[0][j][3]==i and cv2.contourArea(c[j])/E**2>hueco]; o.append(Polygon(mm(k),ints).buffer(0))
    g=unary_union(o).buffer(crece); return g.simplify(tol)
if __name__=='__main__':
    # centros de los motores para fijar la escala: agujeros grandes
    for nom,g in (('A',gA),('B',gB)):
        c=cv2.HoughCircles(cv2.GaussianBlur(g,(0,0),3),cv2.HOUGH_GRADIENT,1,400,param1=120,param2=30,minRadius=int(8*S),maxRadius=int(13*S)); print(nom,(c[0]/S).round(2).tolist() if c is not None else None)
    P={}
    brazo=poli(region(gA,(115,125),235),284.6,308.5); placa=poli(region(gA,(285,290)),284.6,308.5,hueco=.6); print('brazo',brazo.geom_type,[round(v,1) for v in brazo.bounds],round(brazo.area),'placa',placa.geom_type,[round(v,1) for v in placa.bounds],round(placa.area),len(placa.interiors))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    f,a=plt.subplots(1,2,figsize=(14,7))
    for q,p in zip(a,(brazo,placa)):
        for g in ([p] if p.geom_type=='Polygon' else p.geoms):
            for r in [g.exterior,*g.interiors]: x=np.array(r.coords); q.plot(-x[:,1],x[:,0],'k-',lw=1); 
        q.set_aspect('equal'); q.grid(alpha=.3); q.set_title(f'{sum(len(r.coords) for g in ([p] if p.geom_type=="Polygon" else p.geoms) for r in [g.exterior,*g.interiors])} puntos')
    plt.savefig('/tmp/f/ref3/stb5_pol.png',dpi=70)
    json.dump({'brazo':[list(brazo.exterior.coords),[list(r.coords) for r in brazo.interiors]],'placa':[list(placa.exterior.coords),[list(r.coords) for r in placa.interiors]]},open('/home/claude/sim/env/drones/stb5.json','w'))
