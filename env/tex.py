"""Texturas de materiales (1024x1024, repetibles) e impresos de puertas y banderas. Color en lineal dentro; se guardan en sRGB."""
import math,numpy as np, cv2, sys, os
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor
O='/home/claude/sim/assets/tex/'; N=1024; os.makedirs(O,exist_ok=True)
def srgb(x): x=np.clip(x,0,1); return np.where(x<.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def lin(x): x=np.asarray(x,np.float32); return np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4)
def fbm(seed,b=2.0,lo=2,hi=400,ax=1.0,n=N):
    """ruido periódico con espectro 1/f^b (media 0, desviación 1); ax>1 alarga las formas en vertical"""
    r=np.random.default_rng(seed); fx=np.fft.rfftfreq(n)*n; fy=np.fft.fftfreq(n)*n; f=np.sqrt((fx[None])**2+(fy[:,None]*ax)**2); a=np.where((f>=lo)&(f<=hi),1/np.maximum(f,1)**(b/2+.5),0); z=np.fft.irfft2(a*np.exp(2j*np.pi*r.random(f.shape)),s=(n,n)); return ((z-z.mean())/z.std()).astype(np.float32)
def worley(seed,k,ax=1.0,n=N,jit=.95):
    """distancias F1 y F2 e índice de celda, periódico; k celdas por lado"""
    r=np.random.default_rng(seed); ky=max(1,int(round(k/ax))); P=np.stack(np.meshgrid(np.arange(k),np.arange(ky)),-1).astype(np.float32)+.5+(r.random((ky,k,2))-.5)*jit; y,x=np.mgrid[0:n,0:n].astype(np.float32); u=(x+.5)/n*k; v=(y+.5)/n*ky; cu,cv=u.astype(int),v.astype(int); F1=np.full((n,n),9.,np.float32); F2=F1.copy(); I=np.zeros((n,n),np.int32)
    for dy in(-1,0,1):
        for dx in(-1,0,1):
            iu,iv=(cu+dx),(cv+dy); p=P[iv%ky,iu%k]; d=np.hypot(p[...,0]+(iu-iu%k)-u,p[...,1]+(iv-iv%ky)-v); idx=(iv%ky)*k+iu%k; m=d<F1; F2=np.where(m,F1,np.minimum(F2,d)); I=np.where(m,idx,I); F1=np.where(m,d,F1)
    return F1,F2,I
def normal(h,s):
    """h en metros, s = metros por píxel"""
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))/(2*s); dy=(np.roll(h,-1,0)-np.roll(h,1,0))/(2*s); n=np.dstack([-dx,dy,np.ones_like(h)]); return n/np.linalg.norm(n,axis=-1,keepdims=True)
def aoh(h,s,k=1.0,rs=(3,8,20)):
    a=np.zeros_like(h)
    for r in rs: g=cv2.GaussianBlur(np.pad(h,64,mode='wrap'),(0,0),r)[64:-64,64:-64]; a+=np.clip((g-h)/(r*s),0,1)
    return np.clip(1-k*a/len(rs)*2.2,.15,1)
def rgb(*c): return np.array(c,np.float32)
def save(name,alb,h,s,rough,nk=1.0,ak=1.0,ao=None):
    n=normal(h*nk,s); a=aoh(h,s,ak) if ao is None else ao; rough=np.broadcast_to(np.asarray(rough,np.float32),h.shape); Image.fromarray(np.round(np.dstack([srgb(alb),np.clip(rough,0,1)])*255).astype(np.uint8),'RGBA').save(O+f'm_{name}_a.webp',quality=86,method=5,exact=True); Image.fromarray(np.round(np.clip(np.dstack([n[...,:2]*.5+.5,a]),0,1)*255).astype(np.uint8)).save(O+f'm_{name}_n.webp',quality=90,method=5); return name
def seamless(A,ov=96):
    """funde los bordes opuestos conservando la varianza"""
    n=A.shape[0]-ov; 
    for ax in(0,1):
        A=np.swapaxes(A,0,ax); m=A[:n+ov].mean((0,1)) if A.ndim==3 else A.mean(); w=(np.arange(ov)+.5)/ov; w=w*w*(3-2*w); w=w.reshape(-1,*[1]*(A.ndim-1)); q=np.sqrt(w*w+(1-w)**2); lowa=A[:ov]; lowb=A[n:n+ov]; B=A[:n].copy(); B[:ov]=((lowa-m)*w+(lowb-m)*(1-w))/q+m; A=np.swapaxes(B,0,ax)
    return A
def quilt(src,ok,n=N,B=144,ov=48,seed=0,tries=700):
    """textura periódica por acolchado: bloques de la foto cosidos por el camino de mínima diferencia"""
    r=np.random.default_rng(seed); st=B-ov; k=int(np.ceil(n/st)); st=n/k; out=np.zeros((n,n,3),np.float32); fill=np.zeros((n,n),bool); H,W=src.shape[:2]; g=np.log(src@rgb(.25,.6,.15)+.02)[...,None]*1.2; S=np.concatenate([np.log(src+.02),g],-1)
    ys=r.integers(0,H-B,tries*6); xs=r.integers(0,W-B,tries*6); I=np.cumsum(np.cumsum(np.pad((~ok).astype(np.int32),((1,0),(1,0))),0),1); bad=I[ys+B,xs+B]-I[ys,xs+B]-I[ys+B,xs]+I[ys,xs]; m=bad==0; ys,xs=ys[m][:tries],xs[m][:tries]
    def cut(e):
        c=e.copy()
        for i in range(1,len(c)): p=np.pad(c[i-1],1,constant_values=1e9); c[i]+=np.minimum(np.minimum(p[:-2],p[1:-1]),p[2:])
        j=np.zeros(len(c),int); j[-1]=c[-1].argmin()
        for i in range(len(c)-2,-1,-1): lo=max(0,j[i+1]-1); j[i]=lo+c[i,lo:j[i+1]+2].argmin()
        return j
    for by in range(k):
        for bx in range(k):
            iy=(int(round(by*st))+np.arange(B))%n; ix=(int(round(bx*st))+np.arange(B))%n; cur=out[np.ix_(iy,ix)]; f=fill[np.ix_(iy,ix)]; L=np.log(cur+.02); L=np.concatenate([L,np.log(cur@rgb(.25,.6,.15)+.02)[...,None]*1.2],-1); sub=f[::3,::3]; best=None
            if sub.any():
                C=np.stack([S[y:y+B:3,x:x+B:3] for y,x in zip(ys,xs)]); e=((C-L[None,::3,::3])**2).sum(-1); e=(e*sub).sum((1,2)); q=np.argsort(e)[:6]; c=q[r.integers(6)]
            else: c=r.integers(len(ys))
            P=src[ys[c]:ys[c]+B,xs[c]:xs[c]+B]; E=((S[ys[c]:ys[c]+B,xs[c]:xs[c]+B]-L)**2).sum(-1); M=np.ones((B,B),bool)
            if f[:,:ov].mean()>.9: j=cut(E[:,:ov]); M&=np.arange(B)[None]>=j[:,None]
            if f[:ov].mean()>.9: j=cut(E[:ov].T); M&=np.arange(B)[:,None]>=j[None]
            if f[:,-ov:].mean()>.9: j=cut(E[:,-ov:]); M&=np.arange(B)[None]<=(B-ov+j)[:,None]
            if f[-ov:].mean()>.9: j=cut(E[-ov:].T); M&=np.arange(B)[:,None]<=(B-ov+j)[None]
            M=M|~f; w=cv2.GaussianBlur(M.astype(np.float32),(0,0),1.0); w=np.where(f,w,1)[...,None]; out[np.ix_(iy,ix)]=P*w+cur*(1-w); fill[np.ix_(iy,ix)]=True
    return out
def pblur(a,s): p=int(s*3); q=np.pad(a,((p,p),(p,p))+((0,0),)*(a.ndim-2),mode='wrap'); return cv2.GaussianBlur(q,(0,0),s)[p:-p,p:-p]
def cesped():
    sys.path.insert(0,'/home/claude/sim/env'); import suelo_foto as S
    s=2.5; W=rgb(.25,.6,.15); G=lin(S.orto(-3.4,1.6,2.45,7.45,s).astype(np.float32)/255)*.62; P0=G[500:500+1120,362:362+1120]; gi=lambda P:np.clip(((P[...,1]-P[...,0]*.82)/(P.sum(-1)+1e-4)+.075)/.15,0,1)
    g0=gi(P0); gl0=cv2.GaussianBlur(g0,(0,0),14); seco=np.median(P0[gl0<.28],0); verde=np.median(P0[gl0>.62],0); print('seco',seco.round(3),'verde',verde.round(3))
    src=G[1180:1995,640:1484]; ok=np.ones(src.shape[:2],bool); ok[1480-1180:1730-1180,1050-640:1290-640]=False; cs=seco/(seco@W); cv_=verde/(verde@W)
    for nm,sd,base,ref in(('seco',1,.05,seco@W),('verde',2,.88,(verde@W)*1.12)):
        P=quilt(src,ok,seed=sd); g=gi(P); gl=pblur(g,14); L=P@W; D=L/pblur(L,40); c=P/np.maximum(L[...,None],1e-4); jit=np.clip(c/(cs*(1-g[...,None])+cv_*g[...,None]),.72,1.35); m=np.clip(base+(g-gl)[...,None]*.9,0,1); A=np.clip((cs*(1-m)+cv_*m)*jit*ref*(D[...,None]**1.12),.002,.9); h=np.clip(A@W/(A@W).mean(),.2,2.2)*.010; save(nm,A,h.astype(np.float32),s/1000,.92,.55,.5)
    return 'cesped'
def tierra():
    s=2/N; F1,F2,I=worley(3,64); r=np.random.default_rng(1).random(64*64); pe=np.clip(1-F1/.33,0,1)**.5*(r[I]>.72)*(.4+.6*r[I]); h=.006*fbm(4,2.2)+.004*fbm(5,1.2,20)+pe*.010; c=rgb(.235,.175,.120)*(1+.16*fbm(6,2.0)[...,None]+.10*fbm(7,1.0,30)[...,None]); c=c*(1-pe[...,None]*.35)+rgb(.30,.28,.25)*pe[...,None]*.5; return save('tierra',np.clip(c,.02,.8),h,s,.93)
def grava():
    s=1.5/N; r=np.random.default_rng(2); S=8; H=(.002*fbm(12,1.5)).astype(np.float32); C=np.ascontiguousarray((rgb(.17,.145,.115)*(1+.15*fbm(13,1.6)[...,None])).astype(np.float32)); H=np.ascontiguousarray(H); sh=np.ones((N,N),np.float32)
    n=5200
    for i in range(n):
        q=i/n; R=(7+15*r.random()**2.2)*(.55+.45*q); x,y=r.random(2)*N; a=np.sort(r.random(9))*6.283+0*q; rr=R*r.uniform(.78,1.12,9); e=r.uniform(.62,1); th=r.random()*6.28; px,py=np.cos(a)*rr,np.sin(a)*rr*e; X,Y=x+px*np.cos(th)-py*np.sin(th),y+px*np.sin(th)+py*np.cos(th); t=r.random(); col=(np.array([.30,.275,.245])*(1-t)+np.array([.36,.30,.235])*t)*r.uniform(.55,1.3)
        for ox in((0,N) if x<30 else(0,-N) if x>N-30 else(0,)):
            for oy in((0,N) if y<30 else(0,-N) if y>N-30 else(0,)):
                for k,(f,z) in enumerate(((1.12,0),(1,.45),(.80,.8),(.55,1.))): P=np.round(np.c_[x+ox+(X-x)*f,y+oy+(Y-y)*f]*S).astype(np.int32); cv2.fillPoly(H,[P],float(.003+q*.006+z*R*s*.55),cv2.LINE_AA,3); (cv2.fillPoly(C,[P],(col*(.30 if k==0 else .86+.09*k)).tolist(),cv2.LINE_AA,3))
    H=cv2.GaussianBlur(np.pad(H,16,mode='wrap'),(0,0),1.1)[16:-16,16:-16]; return save('grava',np.clip(C*(1+.07*fbm(14,.8,30)[...,None]),.02,.8),H,s,.88)
def hojarasca():
    s=2/N; r=np.random.default_rng(21); H=.004*fbm(22,2.0); C=(rgb(.085,.062,.042)*(1+.25*fbm(23,1.8)[...,None])).astype(np.float32); C=np.ascontiguousarray(C); Hh=np.ascontiguousarray(H.copy()); pal=[(.20,.13,.075),(.26,.18,.10),(.14,.09,.055),(.30,.23,.14),(.17,.125,.07),(.12,.10,.05)]
    for i in range(9000):
        x,y=r.random(2)*N; L=r.uniform(12,34); w=L*r.uniform(.16,.45); a=r.random()*6.28; ca,sa=np.cos(a),np.sin(a); t=np.linspace(0,1,7); wd=np.sin(np.pi*t**.8)**.8*w; px=np.r_[t*L-L/2,(t*L-L/2)[::-1]]; py=np.r_[wd,-wd[::-1]]*.5; X=x+px*ca-py*sa; Y=y+px*sa+py*ca; col=np.array(pal[r.integers(6)])*r.uniform(.6,1.25); z=.004+i/9000*.008
        for ox in((0,N) if x<40 else(0,-N) if x>N-40 else(0,)):
            for oy in((0,N) if y<40 else(0,-N) if y>N-40 else(0,)): q=np.round(np.c_[X+ox,Y+oy]*8).astype(np.int32); cv2.fillPoly(C,[q],col.tolist(),cv2.LINE_AA,3); cv2.fillPoly(Hh,[q],float(z),cv2.LINE_AA,3)
    return save('hojarasca',np.clip(C,.01,.8),Hh,s,.9,1.0,1.2)
def corteza_clara():
    s=1/N; f=fbm(31,2.2,2,300,.5); F1,F2,I=worley(32,7,2.2); cr=np.clip(1-(F2-F1)*9,0,1)*(fbm(33,2)>.2); l=np.zeros((N,N),np.float32); r=np.random.default_rng(3)
    for i in range(520): x,y,w=r.random()*N,r.random()*N,r.uniform(5,30); cv2.ellipse(l,(int(x),int(y)),(int(w),int(r.uniform(1,4))),0,0,360,float(r.uniform(.3,1)),-1,cv2.LINE_AA)
    c=rgb(.47,.44,.375)*(1+.13*f[...,None]); c=c*(1-.70*l[...,None]*rgb(.9,1,1.1))*(1-.55*cr[...,None]); g=np.clip(fbm(34,2.4,1,30)*.5-.2,0,1)[...,None]; c=c*(1-g*.45)+rgb(.26,.27,.18)*g*.45; h=.0022*f-.004*cr-.0015*l; return save('corteza_clara',np.clip(c,.02,.9),h.astype(np.float32),s,.80)
def corteza_oscura():
    s=1/N; w=fbm(41,2.4,2,40)*.05; F1,F2,I=worley(42,17,4.2,jit=1.0); F1b,F2b,I2=worley(43,40,2.5); e=np.clip((F2-F1)*2.2,0,1); e2=np.clip((F2b-F1b)*2,0,1); h=.016*e**.6+.004*e2+.002*fbm(44,1.4,10); r=np.random.default_rng(4).random((17*4+17,1)); c=rgb(.155,.115,.085)*(.45+.75*e[...,None])*(1+.16*fbm(45,1.5,4)[...,None])*(.82+.36*r[I%len(r)]); return save('corteza_oscura',np.clip(c,.01,.7),h.astype(np.float32),s,.92,1,1.3)
def _madera(seed,base,n,ax=26.,gap=.02,horiz=True,var=.25,dk=.6):
    """n tablas por metro, veta a lo largo"""
    y,x=np.mgrid[0:N,0:N]/N; g=fbm(seed,1.6,3,480,1/ax); g2=fbm(seed+1,2.0,2,60,1/ax*2); r=np.random.default_rng(seed); t=(y*n); k=t.astype(int)%n; f=t%1; e=np.minimum(f,1-f)/n; gp=np.clip(1-e/(gap/2),0,1); tone=(1+var*(r.random(n)-.5)*2)[k]; sh=(r.random(n)*N).astype(int); G=np.take_along_axis(g,(np.arange(N)[None]+sh[k]).astype(int)%N,1); G2=np.take_along_axis(g2,(np.arange(N)[None]+sh[k]*3).astype(int)%N,1); c=base*(tone*(1+.17*G+.14*G2)*(1-dk*gp))[...,None]; h=.004*(1-gp)-.012*gp+.0009*G+.004*(r.random(n)[k]-.5); return (c,h) if horiz else (np.rot90(c).copy(),np.rot90(h).copy())
def listones():
    c,h=_madera(51,rgb(.105,.078,.060),7,26,.035,True,.38,.85); c=c*(1+.12*fbm(53,2,1,20)[...,None]); return save('listones',np.clip(c,.006,.7),h.astype(np.float32),1/N,.86)
def madera():
    c,h=_madera(61,rgb(.33,.205,.115),4,30,.010,False,.18,.5); return save('madera',np.clip(c,.01,.8),h.astype(np.float32),1/N,.72)
def zinc():
    s=.912/N; y,x=np.mgrid[0:N,0:N]/N; h=.009*np.cos(2*np.pi*x*12); d=np.clip(fbm(71,2.2,1,60,.12)*.5,-1,1); st=np.clip(fbm(72,1.6,2,200,.05)*.4-.1,0,1); r=np.clip(fbm(73,2.0,3,100)*.6-.95,0,1); c=np.ones((N,N,1),np.float32)*rgb(.62,.625,.62)*(1+.07*d[...,None]); c=c*(1-.28*st[...,None]*rgb(.7,.9,1.1)); c=c*(1-r[...,None]*.7)+rgb(.30,.15,.075)*r[...,None]*.7; seam=(np.abs(y-.5)<.0035); h=h-.002*seam; c=c*(1-.35*seam[...,None]); return save('zinc',np.clip(c,.02,.9),h.astype(np.float32),s,.42+.25*st+.3*r,1,.8)
def teja():
    s=1.25/N; y,x=np.mgrid[0:N,0:N].astype(np.float32)/N; nx,ny=6,3; u=x*nx; r=np.random.default_rng(8); cu=u.astype(int)%nx; fu=u%1; v=y*ny; cv=v.astype(int)%ny; fv=v%1; up=(np.cos((fu-.5)*np.pi*1.25)); hh=np.where(np.abs(fu-.5)<.36,.060*np.clip(np.cos((fu-.5)/.36*np.pi/2),0,1)**.6+.02,-.0+.030*(1-np.cos((np.abs(fu-.5)-.36)/.14*np.pi/2))*0); hh=hh+.026*fv; tone=(.68+.62*r.random((ny,nx)))[cv,cu]; tn=r.random((ny,nx))[cv,cu]; c=(rgb(.36,.150,.082)*(1-tn[...,None])+rgb(.42,.215,.125)*tn[...,None])*tone[...,None]*(1+.14*fbm(81,2,2,200)[...,None]); m=np.clip(fbm(82,1.8,3,90)*.7-.7,0,1)[...,None]; c=c*(1-.6*m)+rgb(.10,.095,.07)*.6*m; dark=np.clip((.985-fv)*60,0,1)*np.clip(fv*30+.35,0,1); c=c*dark[...,None]; c=c*np.where(np.abs(fu-.5)<.40,1,.42)[...,None]; return save('teja',np.clip(c,.008,.8),hh.astype(np.float32),s,.86,.8,1.0)
def estuco():
    s=2/N; h=.0012*fbm(91,1.0,20,400)+.0008*fbm(92,2,2,30); st=np.clip(fbm(93,2,1,60,.15)*.4,0,1); c=np.ones((N,N,1))*rgb(.62,.60,.55)*(1+.035*fbm(94,2,1,60)[...,None])*(1-.16*st[...,None]); return save('estuco',np.clip(c,.02,.95),h.astype(np.float32),s,.9)
def asfalto():
    s=2/N; F1,F2,I=worley(101,150); r=np.random.default_rng(10).random((150*150,1)); c=rgb(.135,.13,.122)*(.65+.7*r[I])*(1+.12*fbm(103,2,1,40)[...,None]); h=.0022*np.clip(1-F1/.6,0,1)**.5; return save('asfalto',np.clip(c,.02,.8),h.astype(np.float32),s,.88)
def tela():
    s=.6/N; y,x=np.mgrid[0:N,0:N]/N; w=(np.sin(2*np.pi*x*256)*np.sin(2*np.pi*y*256))*.00010; h=.0030*fbm(111,2.6,2,40)+w; c=np.ones((N,N,1))*rgb(1,1,1)*(.93+.03*fbm(112,1.6,2,200)[...,None]); return save('tela',np.clip(c,.02,1),h.astype(np.float32),s,.78,1,.4)
# ---------------------------------------------------------------- impresos
FT='/usr/share/fonts'; 
def font(n,s):
    import subprocess; p=subprocess.run(['fc-list'],capture_output=True,text=True).stdout; f=[l.split(':')[0] for l in p.splitlines() if l.split(':')[0].endswith('/'+n)][0]; return ImageFont.truetype(f,s)
NAVY=(30,33,62); ORA=(195,108,83); RED=(178,28,40); CLO=(221,220,221); BLK=(24,23,26); GRY=(150,152,160)
def logo(txt,h,col,sw=None,wide=1.22,fnt='InterDisplay-BlackItalic.otf'):
    """texto en itálica ancha con el arco de Gemfan encima"""
    f=font(fnt,int(h*4)); b=f.getbbox(txt); im=Image.new('L',(b[2]-b[0]+20,b[3]-b[1]+20),0); ImageDraw.Draw(im).text((10-b[0],10-b[1]),txt,255,font=f); im=im.resize((int(im.width*wide/4),int(im.height/4)),Image.LANCZOS); W,H=im.size; pad=int(h*.75) if sw else 4; o=Image.new('RGBA',(W+int(h*.4),H+pad),(0,0,0,0)); o.paste(Image.new('RGBA',im.size,col+(255,)),(0,pad),im)
    if sw:
        S=4; l=Image.new('L',(o.width*S,o.height*S),0); d=ImageDraw.Draw(l); t=np.linspace(0,1,50); x0,x1=W*.30,W*1.02; X=x0+(x1-x0)*t; Y=pad*1.02-(np.sin(t*np.pi*.62)**.8)*pad*.95; th=np.sin(np.pi*np.clip(t,0,1)**.7)*h*.13+1; d.polygon([(a*S,b*S) for a,b in zip(X,Y-th)]+[(a*S,b*S) for a,b in zip(X[::-1],(Y+th*.4)[::-1])],fill=255); l=l.resize(o.size,Image.LANCZOS); o.paste(Image.new('RGBA',o.size,sw+(255,)),(0,0),l)
    return o
def checker(d,x0,y0,x1,y1,nx,ny,a,b):
    for i in range(nx):
        for j in range(ny): d.rectangle([x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny,x0+(x1-x0)*(i+1)/nx-1,y0+(y1-y0)*(j+1)/ny-1],fill=a if (i+j)%2 else b)
def dirt(im,seed,k=.10):
    A=np.asarray(im.convert('RGB')).astype(np.float32); f=cv2.resize(fbm(seed,1.9,2,120),(A.shape[1],A.shape[0])); st=np.clip(cv2.resize(fbm(seed+1,1.5,3,200,.2),(A.shape[1],A.shape[0]))*.5-.1,0,1); return Image.fromarray(np.clip(A*(1-k*.45*np.clip(f+.4,0,2)[...,None])*(1-k*1.1*st[...,None]*rgb(.7,.9,1.15)),0,255).astype(np.uint8))
def banners():
    S=2; W,H=1024*S,128*S; im=Image.new('RGB',(W,H*8)); d=ImageDraw.Draw(im)
    for r,(bg,tx,sw) in enumerate([(NAVY,(235,235,238),RED),(ORA,(242,238,230),(242,238,230)),(BLK,(236,236,236),RED),(GRY,(112,116,132),(150,112,118)),((190,130,113),(212,182,170),(212,182,170)),(CLO,NAVY,RED),(NAVY,None,None),(CLO,None,None)]):
        y=r*H; d.rectangle([0,y,W,y+H],fill=bg)
        if r==0: checker(d,0,y,H*.62,y+H,4,6,CLO,NAVY); checker(d,W-H*.62,y,W,y+H,4,6,CLO,NAVY)
        if r==3: checker(d,0,y,H*.62,y+H,4,6,(176,178,184),(118,122,138)); checker(d,W-H*.62,y,W,y+H,4,6,(176,178,184),(118,122,138))
        if r==2:
            for q in range(9): x=W*(.02+.03*q); d.polygon([(x,y+H*.1+q*6),(x+W*.27,y+H*.5),(x+W*.26,y+H*.56)],fill=RED if q%2 else (60,14,20)); d.polygon([(W-x,y+H*.1+q*6),(W-x-W*.27,y+H*.5),(W-x-W*.26,y+H*.56)],fill=RED if q%2 else (60,14,20))
        if r==7: checker(d,0,y,W,y+H,32,4,CLO,BLK)
        if tx: l=logo('GEMFAN' if r!=5 else 'DRONES DE CARRERAS CHILE',H*(.36 if r!=5 else .30),tx,sw if r!=5 else None,1.25 if r!=5 else 1.05); l=l.transpose(Image.FLIP_LEFT_RIGHT) if r in(3,4) else l; im.paste(l,((W-l.width)//2,int(y+(H-l.height)/2-(H*.03 if r!=5 else 0))),l)
        d.rectangle([0,y,W,y+4],fill=tuple(int(c*.72) for c in bg)); d.rectangle([0,y+H-5,W,y+H],fill=tuple(int(c*.72) for c in bg))
    dirt(im.resize((1024,1024),Image.LANCZOS),200,.07).save(O+'p_banner.webp',quality=92,method=6)
    # mangas: 8 columnas de 128x1024 (0,42 x 2,1 m); u=0 en el palo
    w,h=128*S,1024*S; im=Image.new('RGB',(w*8,h),CLO); d=ImageDraw.Draw(im); t=np.linspace(0,1,40)
    def nav(c,dk,li,red,lines=False,y0=.62):
        X=c*w; d.rectangle([X,0,X+w,h],fill=li); yc=h*(y0+.20*(1-t)**1.6)
        n=8; m=int(8*(h*(1-y0))/w)+1; lay=Image.new('RGB',(w,h),li); ld=ImageDraw.Draw(lay); checker(ld,0,int(h*y0),w,h,n,int(m),li,dk); mk=Image.new('L',(w,h),0); ImageDraw.Draw(mk).polygon([(a*w,b) for a,b in zip(t,yc)]+[(w,h),(0,h)],fill=255); im.paste(lay,(X,0),mk); d.line([(X+a*w,b) for a,b in zip(t,yc)],fill=red,width=int(w*.10),joint='curve')
        if lines:
            for q in range(6): y=h*(.08+.10*q); d.line([(X,y),(X+w,y+h*.085)],fill=dk,width=int(w*.05))
        d.rectangle([X,0,X+w*.10,h],fill=tuple(int(v*.88) for v in li))
    nav(0,(28,30,54),CLO,RED); X=w; d.rectangle([X,0,X+w,h],fill=ORA); checker(d,int(X+w*.30),0,X+w,h,4,46,(238,232,224),ORA)
    nav(2,BLK,CLO,RED,True); nav(3,(128,130,142),(205,204,200),(186,96,100)); X=4*w; d.rectangle([X,0,X+w,h],fill=(190,130,113)); checker(d,int(X+w*.30),0,X+w,h,4,46,(214,204,194),(190,130,113))
    nav(5,RED,CLO,NAVY); d.rectangle([6*w,0,7*w,h],fill=NAVY); d.rectangle([7*w,0,8*w,h],fill=CLO)
    dirt(im.resize((1024,1024),Image.LANCZOS),210,.09).save(O+'p_manga.webp',quality=92,method=6)
    banderas(); return 'impresos'
def banderas():
    """Cuatro columnas de 256x1024: 0 MultiGP blanca y rosa, 1 Killstore, 2 MultiGP de franjas, 3 Gemfan. Cada una se dibuja a escala (E px/m) con el mástil en x=0,
    y=arriba; medidas y colores, de la foto del 26 de julio y del DVR. p_reverso es la misma tela por detrás, más pálida."""
    E=760; ROSA=(203,104,132); KILL=(199,107,66); ROJO=(196,40,44); TIN=(36,40,66); FM='InterDisplay-SemiBold.otf'
    def hoja(w,h,bg): im=Image.new('RGB',(int(w*E),int(h*E)),bg); return im,ImageDraw.Draw(im),(lambda x,z:(x*E,(h-z)*E))
    def texto(im,q,txt,alto,col,x,z,ang,sw=None,wide=1.12,fnt='InterDisplay-BlackItalic.otf'):   # centro (x,z) en metros; ang sobre la horizontal
        l=logo(txt,alto*E*1.38,col,sw,wide,fnt).rotate(ang,expand=True,resample=Image.BICUBIC); c=q(x,z); im.paste(l,(int(c[0]-l.width/2),int(c[1]-l.height/2)),l)
    def cuadros(d,q,x0,z0,n,m,t,col,si=lambda i,j:True):
        for a in range(n):
            for b in range(m):
                if (a+b)%2==0 and si(a,b): d.rectangle([q(x0+a*t,0)[0],q(0,z0+(b+1)*t)[1],q(x0+(a+1)*t,0)[0]-1,q(0,z0+b*t)[1]-1],fill=col)
    def banda(d,q,x0,z0,x1,z1,g,col): d.polygon([q(x0,z0),q(x1,z1),q(x1,z1+g),q(x0,z0+g)],fill=col)
    L=[]
    im,d,q=hoja(.62,2.05,CLO); d.polygon([q(0,0),q(.62,0),q(.62,.60),q(.24,.70),q(0,.60)],fill=ROSA); [banda(d,q,a,b,c,e,.035,ROSA) for a,b,c,e in ((0,.66,.24,.76),(.24,.76,.62,.66))]; cuadros(d,q,.05,.20,8,7,.045,CLO,lambda a,b:abs(a-3.5)<=b*.62+.6); texto(im,q,'MULTIGP',.060,CLO,.24,.085,0,wide=1.05); cuadros(d,q,.03,.80,11,3,.045,TIN,lambda a,b:(a*7+b*5)%11<8-2*b); texto(im,q,'MULTIGP',.140,TIN,.335,1.385,90,wide=1.0); L.append(im)
    im,d,q=hoja(.84,1.40,KILL); an=math.degrees(math.atan2(.40,.242)); texto(im,q,'killstore',.094,(246,242,236),.425,1.00,an,wide=1.0,fnt=FM); w=int(.185*E); ic=Image.new('RGBA',(w,w),(0,0,0,0)); di=ImageDraw.Draw(ic); di.rounded_rectangle([4,4,w-5,int(w*.80)],radius=int(w*.12),outline=(246,242,236,255),width=int(w*.085)); k=logo('k',.060*E*1.38,(246,242,236),None,1.0,FM); ic.paste(k,(int(w*.5-k.width/2),int(w*.40-k.height/2)),k); ic=ic.rotate(an,expand=True,resample=Image.BICUBIC); c=q(.232,.700); im.paste(ic,(int(c[0]-ic.width/2),int(c[1]-ic.height/2)),ic); L.append(im)
    im,d,q=hoja(.62,2.05,CLO); [banda(d,q,0,a,.62,a-1.10,g,co) for a,g,co in ((.62,.085,ROJO),(.80,.085,ROJO),(.98,.085,ROJO),(1.14,.045,TIN))]; texto(im,q,'MULTIGP',.150,TIN,.325,1.30,90,wide=1.0); L.append(im)
    im,d,q=hoja(.62,2.05,CLO); d.polygon([q(0,0),q(.62,0),q(.62,.44),q(0,.30)],fill=NAVY); banda(d,q,0,.33,.62,.47,.04,ROJO); cuadros(d,q,.04,.05,12,4,.045,CLO); texto(im,q,'GEMFAN',.150,NAVY,.285,1.08,90,sw=ROJO,wide=1.05); L.append(im)
    A=Image.new('RGB',(1024,1024)); [A.paste(x.resize((256,1024),Image.LANCZOS),(256*i,0)) for i,x in enumerate(L)]; A=dirt(A,220,.05); A.save(O+'p_bandera.webp',quality=92,method=6)
    F=np.asarray(A).astype(np.float32)/255; l=np.where(F<=.04045,F/12.92,((F+.055)/1.055)**2.4); b=.80*l+.20*np.array([.62,.60,.56]); b=b*.92; b=np.where(b<.0031308,12.92*b,1.055*np.maximum(b,0)**(1/2.4)-.055); Image.fromarray((b*255+.5).clip(0,255).astype(np.uint8)).save(O+'p_reverso.webp',quality=92,method=6)
def xibalba():
    """Telas de la pista Xibalba en Pirque, con dibujo propio (grecas y pirámides escalonadas, sin marcas). p_lona: cuatro lonas de 2 x 2 m, en casillas de 512; lo
    que hay que leer va en el metro de abajo, porque los cubos y la valla solo enseñan esa parte. p_xib: travesaños de 2 x 0,30 m en filas de 154 y mangas en
    columnas de 96 desde y=470, por parejas (izquierda y derecha)."""
    GRECA=['#######.','#.....#.','#.###.#.','#.#...#.','#.#####.','#.......','########']; ROJ=(176,30,38); BLA=(226,224,219); CAR=(44,46,53); GRI=(86,90,100); NEG=(17,17,20); AMA=(233,176,34)
    def greca(d,x,y,w,h,n,col):
        c=w/(8*n); f=h/7
        for t in range(n):
            for j,l in enumerate(GRECA):
                for i,k in enumerate(l):
                    if k=='#': d.rectangle([x+(8*t+i)*c,y+j*f,x+(8*t+i+1)*c,y+(j+1)*f],fill=col)
    def piramide(d,cx,yb,w,h,n,col,gi=1):
        for i in range(n): a=w/2*(1-i/n); d.rectangle([cx-a,min(yb-gi*h*(i+1)/n,yb-gi*h*i/n),cx+a,max(yb-gi*h*(i+1)/n,yb-gi*h*i/n)],fill=col)
    def pon(im,txt,h,col,cx,cy,wide=1.12,ang=0,fnt='InterDisplay-Black.otf',maxw=None):
        l=logo(txt,h,col,None,wide,fnt)
        if maxw and l.width>maxw: l=l.resize((int(maxw),int(l.height*maxw/l.width)),Image.LANCZOS)
        if ang: l=l.rotate(ang,expand=True,resample=Image.BICUBIC)
        im.paste(l,(int(cx-l.width/2),int(cy-l.height/2)),l)
    K=1024; H=Image.new('RGB',(2*K,2*K),BLA)
    def casilla(c,bg,f): im=Image.new('RGB',(K,K),bg); f(im,ImageDraw.Draw(im)); d=ImageDraw.Draw(im); d.rectangle([0,0,K-1,K-1],outline=tuple(int(v*.7) for v in bg),width=10); H.paste(im,((c%2)*K,(c>>1)*K))
    def c0(im,d): greca(d,0,60,K,120,6,ROJ); [piramide(d,K*(i+.5)/4,K,K/4,170,5,ROJ) for i in range(4)]; piramide(d,K/2,470,520,230,6,(205,202,196)); pon(im,'XIBALBA',215,ROJ,K/2,610,1.0,maxw=K*.90)
    def c1(im,d): greca(d,0,60,K,120,6,GRI); [piramide(d,K*(i+.5)/4,K,K/4,120,4,GRI) for i in range(4)]; piramide(d,K/2,470,520,230,6,(58,61,69)); pon(im,'LATAM',210,BLA,K/2,590,1.05,maxw=K*.80); pon(im,'2027',170,(206,48,52),K/2,790,1.05)
    def c2(im,d):
        for i,(r,co) in enumerate([(390,AMA),(318,NEG),(264,AMA),(192,NEG),(138,AMA),(66,NEG)]):
            for j in range(6): a=r*(1-j/6); b=r*(j+1)/6; d.rectangle([K/2-a,K/2-b,K/2+a,K/2+b],fill=co)
        greca(d,0,30,K,80,8,AMA); greca(d,0,K-110,K,80,8,AMA)
    def c3(im,d): greca(d,0,60,K,120,6,BLA); piramide(d,K/2,470,520,230,6,(150,22,30)); pon(im,'DRONES DE',120,BLA,K/2,590,1.0,maxw=K*.86); pon(im,'CARRERAS',150,BLA,K/2,735,1.0,maxw=K*.86); pon(im,'CHILE',150,BLA,K/2,895,1.0)
    [casilla(i,bg,f) for i,(bg,f) in enumerate([(BLA,c0),(CAR,c1),(NEG,c2),(ROJ,c3)])]; dirt(H.resize((1024,1024),Image.LANCZOS),230,.06).save(O+'p_lona.webp',quality=92,method=6)
    S=2; F,A,Y0,V=154*S,96*S,470*S,540*S; im=Image.new('RGB',(1024*S,1024*S),(120,120,120)); d=ImageDraw.Draw(im)
    for r,(bg,tx,gr,txt) in enumerate([(ROJ,BLA,BLA,'XIBALBA'),(BLA,ROJ,CAR,'LATAM 2027'),(NEG,AMA,AMA,'XIBALBA')]):
        y=r*F; W=1024*S; d.rectangle([0,y,W,y+F],fill=bg); g=F*.62; [greca(d,x,y+F*.19,g*8/7*2,g,2,gr) for x in (F*.12,W-F*.12-g*8/7*2)]; pon(im,txt,F*.60,tx,W/2,y+F*.49,1.12,maxw=W*.46); d.rectangle([0,y,W,y+3],fill=tuple(int(c*.72) for c in bg)); d.rectangle([0,y+F-4,W,y+F],fill=tuple(int(c*.72) for c in bg))
        for q in (0,1):
            x=(2*r+q)*A; d.rectangle([x,Y0-8,x+A,Y0+V+8],fill=bg); L=Image.new('RGB',(A,V+16),bg); e=ImageDraw.Draw(L); n=7; [piramide(e,A/2,V+16-i*A*.62,A*.86,A*.50,5,gr) for i in range(n)] ; e.rectangle([0,0,A,V*.36],fill=bg); pon(L,'2027' if r!=1 else 'PIRQUE',A*.52,tx,A/2,V*.20,1.0,90 if q==0 else -90,maxw=V*.30); im.paste(L,(x,Y0-8))
    dirt(im.resize((1024,1024),Image.LANCZOS),240,.07).save(O+'p_xib.webp',quality=92,method=6); return 'xibalba'
ALL=dict(xibalba=xibalba,cesped=cesped,tierra=tierra,grava=grava,hojarasca=hojarasca,corteza_clara=corteza_clara,corteza_oscura=corteza_oscura,listones=listones,madera=madera,zinc=zinc,teja=teja,estuco=estuco,asfalto=asfalto,tela=tela,impresos=banners)
MAT=['seco','verde','tierra','grava','hojarasca','corteza_clara','corteza_oscura','listones','madera','zinc','teja','estuco','asfalto','tela']   # orden de capas en la textura
def run(k): return ALL[k]()
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(run,sys.argv[1:] or list(ALL)): print(r,flush=True)
