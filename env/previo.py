"""Ensayo rápido de una toma a bordo: dibuja telas, tubos y trazada en perspectiva con la misma lente, sin tarjeta gráfica. Sirve para juzgar la vuelta antes de grabarla.
uso: previo.py trazada.json salida.mp4|carpeta cam [fps] [desde hasta]"""
import sys,os,json,math,numpy as np,cv2,subprocess
sys.path.insert(0,'/home/claude/sim/env')
from vista import *
W,H,LK=640,360,.5
class Previo:
    def __init__(s,pasos,fh=72.):
        s.pa=pasos; s.tx=math.tan(LK*math.radians(fh)); s.ty=s.tx*H/W; Q=[]; 
        for g in pasos.T['col']:
            if g[0] in (3,5):
                c=np.array([g[2],g[3],g[4]]); hx,hy,hz=g[5:8]; yaw=g[9]; inc=g[12] if len(g)>12 else 0; cy,sy,ci,si=math.cos(yaw),math.sin(yaw),math.cos(inc),math.sin(inc); E=np.array([[cy*ci,sy*ci,si],[-sy,cy,0],[-cy*si,-sy*si,ci]]); h=np.array([hx,hy,hz]); k=int(np.argmin(h)); a,b=[j for j in range(3) if j!=k]; n=7
                u=np.linspace(-1,1,n); bo=[(x,-1) for x in u]+[(1,x) for x in u[1:]]+[(-x,1) for x in u[1:]]+[(-1,-x) for x in u[1:-1]]; q=np.array([c+E[a]*h[a]*x+E[b]*h[b]*y for x,y in bo]); col=(60,60,220) if g[0]==3 else (90,80,70); Q.append((q,c,col))
        s.Q=Q; s.tub=[np.array([[a*(1-t)+b*t for a,b in zip(g[2:5],g[5:8])] for t in np.linspace(0,1,8)]) for g in pasos.T['col'] if g[0]==0]
        yy,xx=np.mgrid[0:H,0:W]; X=(xx+.5-W/2)/(W/2)*s.tx; Y=-(yy+.5-H/2)/(H/2)*s.ty; r=np.hypot(X,Y); th=np.arctan(r)/LK; s.ray=np.stack([np.sin(th)*X/np.maximum(r,1e-9),np.sin(th)*Y/np.maximum(r,1e-9),np.cos(th)],2)
    def proy(s,p,cp,E):
        d=(p-cp)@E.T; h=np.maximum(np.hypot(d[:,0],d[:,1]),1e-9); th=np.arctan2(h,d[:,2]); k=np.tan(np.minimum(LK*th,1.45)); return np.c_[(d[:,0]/h*k/s.tx+1)*W/2,(1-d[:,1]/h*k/s.ty)*H/2],d[:,2],np.linalg.norm(d,axis=1)
    def cuadro(s,cp,e,d,u,cinta=None,marco=None,marco2=None,txt=''):
        E=np.stack([d,u,e]); ray=s.ray@E; z=ray[...,2]; t=np.where(z<-1e-3,cp[2]/np.maximum(-z,1e-3),1e9); gx,gy=cp[0]+ray[...,0]*t,cp[1]+ray[...,1]*t; ch=((np.floor(gx)+np.floor(gy))%2)*np.clip(12/np.maximum(t,1),0,1)*16
        im=np.empty((H,W,3),np.float32); su=z<-1e-3; im[...]=np.stack([200+40*z,150+60*z,90+90*z],2); im[su]=np.stack([70+ch,125+ch,110+ch],2)[su]; im=np.clip(im,0,255).astype(np.uint8)
        D=[(np.linalg.norm(c-cp),q,col) for q,c,col in s.Q]; 
        for t in s.tub: D.append((np.linalg.norm(t.mean(0)-cp),t,None))
        if cinta is not None:
            for q,col in cinta:
                p,zz,di=s.proy(q,cp,E); 
                for i in range(len(p)-1):
                    if zz[i]>0 and zz[i+1]>0 and di[i]>.25: D.append((di[i],p[i:i+2],col))
        for di,q,col in sorted(D,key=lambda x:-x[0]):
            if col is None: 
                p,zz,_=s.proy(q,cp,E)
                if zz.max()>.0:
                    m=zz>-.05
                    if m.sum()>1: cv2.polylines(im,[(p[m]*8).astype(np.int32)],False,(235,235,235),max(1,int(9/max(di,1))),cv2.LINE_AA,3)
            elif len(q)==2 and q.shape[1]==2: 
                if np.abs(q).max()<4000: cv2.line(im,tuple(int(v) for v in q[0]*8),tuple(int(v) for v in q[1]*8),col,max(1,int(70/max(di,.7))),cv2.LINE_AA,3)
            else:
                p,zz,dd=s.proy(q,cp,E)
                if zz.min()>-.3*dd.min() and dd.min()>.12: cv2.fillPoly(im,[(p*8).astype(np.int32)],col,cv2.LINE_AA,3); cv2.polylines(im,[(p*8).astype(np.int32)],True,(240,240,240),1,cv2.LINE_AA,3)
        for m,col in ((marco2,(40,150,255)),(marco,(60,255,60))):
            if m is not None:
                p,zz,_=s.proy(m,cp,E)
                if zz.max()>0 and np.abs(p).max()<6000: cv2.polylines(im,[(p*8).astype(np.int32)],True,col,3,cv2.LINE_AA,3)
        if txt: cv2.putText(im,txt,(8,20),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,0,0),3,cv2.LINE_AA); cv2.putText(im,txt,(8,20),cv2.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),1,cv2.LINE_AA)
        return im
def marcos(pasos,L):
    o=[]; C=pasos.centro(L)
    for i,k in enumerate(pasos.i):
        g=pasos.g[k]; l,m=np.array(g['l']),np.array(g['m']); w=g['iw'] if g['k']!='h' else 1.1; h=(g['ih']-g['i0'])/2 if g['k']!='h' else 1.1; b=[(-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0)]; o.append(np.array([C[i]+l*w*x+m*h*y for x,y in b]))
    return o
def pelicula(L,h,cam,sal,fps=20,desde=0,hasta=None,dt=.02,fh=72.):
    pa=Pasos(); q=analiza(L,pa,h=h,cam=cam,dt=dt,fh=fh); s=Previo(pa,fh); e,d,u=camara(q['R'],cam); MC=marcos(pa,L); n=len(q['t']); hasta=hasta or q['Tv']; tt=np.arange(desde,hasta,1/fps); F=[]; f=q['f']/np.linalg.norm(q['f'],axis=1,keepdims=True); rib=q['P']-f*.42; rib[:,2]=np.maximum(rib[:,2],.05); X=q['X']; N=len(X)
    for t in tt:
        i=int(round(t/dt))%n; g=q['sig'][i]; j=(g+1)%N; a=X[g]; b=X[j]; tn=i*dt; r1=np.arange(i,i+int(((a-tn)%q['Tv'])/dt)+1,4)%n; r2=np.arange(int(a/dt),int(a/dt)+int(((b-a)%q['Tv'])/dt)+1,4)%n
        F.append(s.cuadro(q['P'][i]+q['R'][i][:,0]*.03,e[i],d[i],u[i],[(rib[r2],(40,140,250)),(rib[r1],(70,230,70))],MC[g],MC[j],f"{t%q['Tv']:.1f} s  {pa.nom[g]}"))
    return tt,F,q
def hoja(F,tt,sal,col=6,esc=.5):
    T=[cv2.resize(f,None,fx=esc,fy=esc,interpolation=cv2.INTER_AREA) for f in F]; h,w=T[0].shape[:2]; r=math.ceil(len(T)/col); o=np.zeros((r*(h+3),col*(w+3),3),np.uint8)
    for i,f in enumerate(T): y,x=divmod(i,col); o[y*(h+3):y*(h+3)+h,x*(w+3):x*(w+3)+w]=f
    cv2.imwrite(sal,o,[cv2.IMWRITE_JPEG_QUALITY,85])
def video(F,sal,fps):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-crf','24','-pix_fmt','yuv420p',sal],stdin=subprocess.PIPE)
    for f in F: p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
