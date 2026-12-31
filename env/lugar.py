"""Parque Ecuestre de Pirque: edificios, vallas, árboles y suelo a partir de lo medido sobre el satélite y las fotos.
Marco: x este, y norte, z arriba (m). Vértice de 32 bytes: pos f32x3 · normal i8x3 + viento · tangente i8x3 + signo · uv f32x2 · tinte rgb + material (u8x4)"""
import numpy as np, json, math, cv2, sys
from PIL import Image
OUT='/home/claude/sim/assets/'; MAT=['seco','verde','tierra','grava','hojarasca','corteza_clara','corteza_oscura','listones','madera','zinc','teja','estuco','asfalto','tela']; M={n:i for i,n in enumerate(MAT)}; M.update(banner=20,manga=21,bandera=22,liso=30,metal=31,luz=32,vidrio=33)
nz=lambda v:np.asarray(v,float)/max(np.linalg.norm(v),1e-9)
V=lambda *a:np.array(a,float)
class Mesh:
    def __init__(s): s.v=[];s.i=[];s.n=0
    def grid(s,P,N,T,uv,mat,tint,flip=False,wind=None):
        """P: (a,b,3) malla regular"""
        a,b=P.shape[:2]; m=a*b; N=np.broadcast_to(N,P.shape).reshape(-1,3); T=np.broadcast_to(T,P.shape).reshape(-1,3); uv=np.asarray(uv,float).reshape(-1,2); q=np.zeros(m,dtype=[('p','<f4',3),('n','i1',4),('t','i1',4),('uv','<f4',2),('c','u1',4)]); q['p']=P.reshape(-1,3); n=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); t=T/np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-9); q['n'][:,:3]=np.round(n*127); q['t'][:,:3]=np.round(t*127); q['t'][:,3]=127; q['uv']=uv; tint=np.asarray(tint,float); q['c'][:,:3]=np.round(np.clip(np.sqrt(np.broadcast_to(tint,(m,3))),0,1)*255); q['c'][:,3]=M[mat] if isinstance(mat,str) else mat
        if wind is not None: q['n'][:,3]=np.round(np.clip(np.asarray(wind).ravel(),0,1)*127)
        k=(np.arange(a-1)[:,None]*b+np.arange(b-1)[None]).ravel(); I=np.stack([k,k+1,k+b+1,k,k+b+1,k+b],1).reshape(-1,3)
        # orienta el triángulo según la normal
        Q=q['p']; fn=np.cross(Q[I[:,1]]-Q[I[:,0]],Q[I[:,2]]-Q[I[:,0]]); w=(fn*n[I[:,0]]).sum(1)<0; I[w]=I[w][:,[0,2,1]]; s.v.append(q); s.i.append((I+s.n).astype(np.uint32)); s.n+=m
    def quad(s,o,u,v,mat,tint=(1,1,1),tile=1.0,e=1.5,uv0=(0,0),uvs=None,nrm=None,swap=False):
        """rectángulo o + u·a + v·b; tile = metros por repetición de la textura"""
        o,u,v=map(lambda x:np.asarray(x,float),(o,u,v)); lu,lv=np.linalg.norm(u),np.linalg.norm(v); a=max(1,int(math.ceil(lv/e))); b=max(1,int(math.ceil(lu/e))); A,B=np.meshgrid(np.linspace(0,1,a+1),np.linspace(0,1,b+1),indexing='ij'); P=o+B[...,None]*u+A[...,None]*v; n=np.cross(u,v) if nrm is None else np.asarray(nrm,float); U=np.dstack([uv0[0]+B*lu/tile,uv0[1]+A*lv/tile]) if uvs is None else np.dstack([uvs[0]+B*(uvs[2]-uvs[0]),uvs[1]+A*(uvs[3]-uvs[1])])
        if swap: U=U[...,::-1]
        s.grid(P,n,v if swap else u,U,mat,tint)
    def box(s,c,ax,h,mat,tint=(1,1,1),tile=1.0,e=1.5,faces='xXyYzZ',swap=False):
        """caja centrada en c con ejes ax (filas) y semilados h"""
        c=np.asarray(c,float); ax=np.asarray(ax,float); x,y,z=ax[0]*h[0],ax[1]*h[1],ax[2]*h[2]
        for f in faces:
            if f=='X': s.quad(c+x-y-z,2*y,2*z,mat,tint,tile,e,swap=swap)
            if f=='x': s.quad(c-x+y-z,-2*y,2*z,mat,tint,tile,e,swap=swap)
            if f=='Y': s.quad(c+y+x-z,-2*x,2*z,mat,tint,tile,e,swap=swap)
            if f=='y': s.quad(c-y-x-z,2*x,2*z,mat,tint,tile,e,swap=swap)
            if f=='Z': s.quad(c+z-x-y,2*x,2*y,mat,tint,tile,e,swap=swap)
            if f=='z': s.quad(c-z-x+y,2*x,-2*y,mat,tint,tile,e,swap=swap)
    def tube(s,P,r,mat,tint=(1,1,1),k=8,tile=1.0,cap=False):
        P=np.asarray(P,float); r=np.broadcast_to(r,(len(P),)); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); ref=V(.1,.98,.17) if abs(T[0][1])<.9 else V(.98,.1,.17); A=np.cross(T,ref); A/=np.linalg.norm(A,axis=1,keepdims=True); B=np.cross(T,A); an=np.linspace(0,2*np.pi,k+1); N=A[:,None]*np.cos(an)[None,:,None]+B[:,None]*np.sin(an)[None,:,None]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; U=np.dstack(np.broadcast_arrays(an[None]/(2*np.pi)*max(1,round(2*np.pi*r.mean()/tile*4))/4,L[:,None]/tile)); s.grid(P[:,None]+N*r[:,None,None],N,B[:,None]*np.cos(an)[None,:,None]-A[:,None]*np.sin(an)[None,:,None],U,mat,tint)
    def post(s,x,y,z0,z1,r,mat,tint=(1,1,1),k=8,tile=1.0): n=max(1,int((z1-z0)/1.2)); s.tube([[x,y,z0+(z1-z0)*i/n] for i in range(n+1)],r,mat,tint,k,tile)
    def pack(s): v=np.concatenate(s.v); i=np.concatenate(s.i).ravel(); return v,i
m=Mesh(); COL=[]   # colisionadores: tipo,id,ax,ay,az,bx,by,bz,r,yaw,rigidez (1 = muro),rozamiento
def cbox(c,h,yaw=0,idn=1,mu=.5): COL.append([1,idn,*map(float,c),*map(float,h),0,yaw,1,mu])
def ccap(a,b,r,idn=2,soft=1,mu=.5): COL.append([0,idn,*map(float,a),*map(float,b),r,0,soft,mu])
WHITE=(.86,.86,.84); DARK=(.42,.36,.32); REDZ=(.62,.115,.085); WARM=(.62,.50,.40)
class Fr:
    """marco local girado: x' a lo largo de ang (grados desde el este), origen o"""
    def __init__(s,o,ang): a=math.radians(ang); s.o=V(*o); s.ex=V(math.cos(a),math.sin(a),0); s.ey=V(-math.sin(a),math.cos(a),0); s.ez=V(0,0,1); s.ax=np.array([s.ex,s.ey,s.ez]); s.yaw=a
    def p(s,x,y,z=0): return s.o+s.ex*x+s.ey*y+s.ez*z
def gable(f,L,W,ze,zr,ov=.45,mat='zinc',tint=(1,1,1),tile=.912,th=.05,e=1.6,ends=None,endtint=(1,1,1),under='madera',utint=DARK):
    """tejado a dos aguas: cumbrera a lo largo de x', centrado en el origen del marco"""
    sl=(zr-ze)/(W/2); 
    for sg in(1,-1):
        a=f.p(-L/2-ov,0,zr); u=f.ex*(L+2*ov); v=f.ey*sg*(W/2+ov)-f.ez*sl*(W/2+ov); n=np.cross(u,v); n=n if n[2]>0 else -n
        m.quad(a,u,v,mat,tint,tile,e,nrm=n); m.quad(a-f.ez*th,u,v,under,utint,1.0,e,nrm=-n)
        ed=f.p(-L/2-ov,sg*(W/2+ov),ze-sl*ov); m.quad(ed-f.ez*.16,u,f.ez*.17,'liso',WHITE if mat=='zinc' and tint[0]>.8 else tuple(np.array(tint)*.7),1,e,nrm=f.ey*sg)
        for ex in(-1,1): m.quad(f.p(ex*(L/2+ov),0,zr-.16),v,f.ez*.17,'liso',WHITE if mat=='zinc' and tint[0]>.8 else tuple(np.array(tint)*.7),1,e,nrm=f.ex*ex)
    if ends:
        for ex in(-1,1):
            nq=6; ys=np.linspace(-W/2,W/2,nq*2+1); zt=ze+sl*(W/2-np.abs(ys)); P=np.stack([np.stack([f.p(ex*L/2,y,ze-.02) for y in ys]),np.stack([f.p(ex*L/2,y,z) for y,z in zip(ys,zt)])]); U=np.dstack([np.tile(ys,(2,1)),np.stack([ys*0,zt-ze])]); m.grid(P,f.ex*ex,f.ey,U,ends,endtint)
    c=f.p(0,0,(ze+zr)/2); cbox(c,(L/2+ov,W/2+ov,max(.12,(zr-ze)/2)),f.yaw,1)
def hip(f,L,W,ze,zr,ov=.5,mat='zinc',tint=REDZ,tile=.912,e=1.4,under='madera',utint=DARK):
    hl,hw=L/2+ov,W/2+ov; r=hl-hw; zz=ze-(zr-ze)*ov/(W/2); C=[f.p(-hl,-hw,zz),f.p(hl,-hw,zz),f.p(hl,hw,zz),f.p(-hl,hw,zz)]; R0,R1=f.p(-r,0,zr),f.p(r,0,zr)
    def face(a,b,c,d):
        lu=np.linalg.norm(b-a); lv=np.linalg.norm((c+d)/2-(a+b)/2); na=max(2,int(lv/e)+1); nb=max(2,int(lu/e)+1); A,B=np.meshgrid(np.linspace(0,1,na+1),np.linspace(0,1,nb+1),indexing='ij'); lo=a+(b-a)*B[...,None]; hi=d+(c-d)*B[...,None]; P=lo+(hi-lo)*A[...,None]; u=nz(b-a); n=np.cross(b-a,(c+d)/2-(a+b)/2); n=n if n[2]>0 else -n; vv=nz(np.cross(n,u)); vv=vv if vv[2]>0 else -vv; U=np.dstack([(P-a)@u/tile,(P-a)@vv/tile]); m.grid(P,n,u,U,mat,tint); m.grid(P-V(0,0,.05),-n,u,U,under,utint)
    face(C[0],C[1],R1,R0); face(C[2],C[3],R0,R1); face(C[1],C[2],R1,R1); face(C[3],C[0],R0,R0)
    for a,b in zip(C,C[1:]+C[:1]): d=nz(np.cross(b-a,V(0,0,1))); m.quad(a-V(0,0,.18),b-a,V(0,0,.19),'liso',tuple(np.array(tint)*.75),1,e,nrm=d)
    cbox(f.p(0,0,(ze+zr)/2),(hl,hw,(zr-ze)/2+.05),f.yaw,1)
def walls(f,L,W,z0,z1,mat,tint,tile=1.0,e=1.5,sides='NSEW',coll=True):
    for k in sides: 
        if k=='N': m.quad(f.p(L/2,W/2,z0),-f.ex*L,f.ez*(z1-z0),mat,tint,tile,e)
        if k=='S': m.quad(f.p(-L/2,-W/2,z0),f.ex*L,f.ez*(z1-z0),mat,tint,tile,e)
        if k=='E': m.quad(f.p(L/2,-W/2,z0),f.ey*W,f.ez*(z1-z0),mat,tint,tile,e)
        if k=='W': m.quad(f.p(-L/2,W/2,z0),-f.ey*W,f.ez*(z1-z0),mat,tint,tile,e)
    if coll: cbox(f.p(0,0,(z0+z1)/2),(L/2,W/2,(z1-z0)/2),f.yaw,1)
def windows(f,side,L,W,xs,z0,w,h,shut=(.30,.18,.10)):
    d,o=(f.ex,1) if side in 'NS' else (f.ey,1); n=dict(N=f.ey,S=-f.ey,E=f.ex,W=-f.ex)[side]; off=W/2 if side in 'NS' else L/2
    for x in xs: c=f.o+d*x+n*(off+.02)+f.ez*(z0+h/2); ax=np.array([d,n,f.ez]); m.box(c,ax,(w/2,.02,h/2),'vidrio',(.10,.12,.13),1,2); m.box(c+f.ez*(h/2+.04),ax,(w/2+.07,.05,.05),'liso',shut,1,2); m.box(c-f.ez*(h/2+.03),ax,(w/2+.07,.06,.035),'liso',shut,1,2); [m.box(c+d*sg*(w/2+.035),ax,(.035,.045,h/2),'liso',shut,1,2) for sg in(1,-1)]; m.box(c+n*.025,ax,(.018,.012,h/2),'liso',shut,1,2)
def rail(f,x0,x1,y,zs,hw,th,mat,tint,coll=True,e=1.6):
    for z in zs: m.box(f.p((x0+x1)/2,y,z),f.ax,((x1-x0)/2,th/2,hw/2),mat,tint,1.0,e,faces='yYZz')
    if coll: cbox(f.p((x0+x1)/2,y,(zs[0]+zs[-1])/2),((x1-x0)/2,th/2+.01,(zs[-1]-zs[0]+hw)/2),f.yaw,3)
# ------------------------------------------------------------------ galpón blanco (establo) al oeste del césped
ANG=-77.6   # eje largo: de norte a sur con 12,4° hacia el este
g=Fr((-23.75,-17.75,0),ANG); L,W=28.8,11.8
gable(g,L,W,3.05,4.35,.5,'zinc',(1,1,1)); 
for sg in(1,-1):   # linterna de cumbrera: segunda línea blanca que se ve en el vídeo
    m.quad(g.p(-L/2-.3,0,4.86),g.ex*(L+.6),g.ey*sg*1.15-g.ez*.25,'zinc',(1,1,1),.912,1.6,nrm=g.ez+g.ey*sg*.2); m.quad(g.p(-L/2-.3,sg*1.15,4.48),g.ex*(L+.6),g.ez*.14,'liso',WHITE,1,1.6,nrm=g.ey*sg); m.quad(g.p(-L/2-.3,sg*.95,4.12),g.ex*(L+.6),g.ez*.42,'listones',(.35,.3,.27),1,1.6,nrm=g.ey*sg)
for k in range(9):
    x=-L/2+L*k/8
    for y in(-W/2,-W/6,W/6,W/2): q=g.p(x,y); m.box(g.p(x,y,1.475),g.ax,(.075,.075,1.475),'madera',DARK,1.0,1.6,'xXyY',True); ccap(g.p(x,y,0),g.p(x,y,2.85),.08)   # por debajo de la chapa: el alero está a 3,05
    m.box(g.p(x,0,2.88),g.ax,(.05,W/2,.09),'madera',DARK,1.0,2.0,'xXz')
for y in(-W/2,W/2): rail(g,-L/2,L/2,y,[.32,.62,.92,1.22,1.52,1.95,2.45],.17,.035,'listones',(.75,.70,.66))
for y in(-W/6,W/6): rail(g,-L/2,L/2,y,[.35,.75,1.15,1.55],.16,.03,'listones',(.6,.55,.5),False)
for k in(0,2,4,6,8):
    x=-L/2+L*k/8; f2=Fr(g.p(x,0),ANG+90); rail(f2,-W/2,W/2,0,[.32,.62,.92,1.22,1.52] if k not in(0,8) else [.32,.62,.92,1.22,1.52,1.95,2.45],.17,.03,'listones',(.7,.64,.6),k in(0,8))
# fardos y tambores dentro, para que el interior no esté vacío
for i,(x,y) in enumerate([(-11,2.5),(-10.9,3.7),(-9.8,2.6),(-3,-3.6),(5,3.1),(6.1,3.3),(9,-3)]): m.box(g.p(x,y,.24),g.ax,(.48,.24,.24),'tierra',(1.5,1.35,.85),1,2); 
# ------------------------------------------------------------------ quincho de los pilotos: techo rojo a cuatro aguas junto a la palmera grande
q=Fr((-23.55,8.05,0),ANG); QL,QW=13.6,6.2; hip(q,QL,QW,2.55,3.95,.75)
m.box(q.p(0,0,.05),q.ax,(QL/2+.35,QW/2+.35,.06),'asfalto',(1.5,1.42,1.3),2,1.5,'xXyYZ'); cbox(q.p(0,0,.05),(QL/2+.35,QW/2+.35,.06),q.yaw,1)
for k in range(6):
    x=-QL/2+QL*k/5
    for y in(-QW/2,QW/2): m.box(q.p(x,y,1.3),q.ax,(.08,.08,1.28),'madera',(.55,.42,.33),1.0,1.4,'xXyY',True); ccap(q.p(x,y,0),q.p(x,y,2.5),.09)
    m.box(q.p(x,0,2.50),q.ax,(.05,QW/2,.08),'madera',(.55,.42,.33),1,2)
for y in(-QW/2,QW/2): m.box(q.p(0,y,2.48),q.ax,(QL/2+.1,.05,.09),'madera',(.55,.42,.33),1,1.6)
rail(q,-QL/2,-1.4,QW/2,[.30,.60,.90],.13,.035,'listones',(.9,.8,.72)); rail(q,1.4,QL/2,QW/2,[.30,.60,.90],.13,.035,'listones',(.9,.8,.72))
m.quad(q.p(QL/2,-QW/2,.1),-q.ex*QL,q.ez*2.4,'listones',(1.1,.86,.68),1,1.5,nrm=q.ey); m.quad(q.p(QL/2,-QW/2-.04,.1),-q.ex*QL,q.ez*2.4,'listones',(.9,.75,.62),1,1.5,nrm=-q.ey); cbox(q.p(0,-QW/2,1.3),(QL/2,.04,1.2),q.yaw,1)
for x,y in((-4.2,.3),(-1.2,.3),(3.6,.4)):    # mesas y bancas
    m.box(q.p(x,y,.76),q.ax,(1.0,.40,.03),'madera',(1.0,.85,.7),1,2); [m.box(q.p(x+sx*.8,y+sy*.28,.42),q.ax,(.035,.035,.33),'madera',(.7,.55,.45),1,2,'xXyY') for sx in(-1,1) for sy in(-1,1)]; [m.box(q.p(x,y+sy*.75,.45),q.ax,(1.0,.15,.025),'madera',(.9,.75,.6),1,2) for sy in(-1,1)]; [m.box(q.p(x+sx*.8,y+sy*.75,.26),q.ax,(.03,.12,.17),'madera',(.7,.55,.45),1,2,'xXyY') for sx in(-1,1) for sy in(-1,1)]; cbox(q.p(x,y,.4),(1,.8,.4),q.yaw,1)
r=np.random.default_rng(4)
for i in range(11): x,y=[(-4.2,.3),(-1.2,.3),(3.6,.4)][i%3]; c=[(.05,.05,.06),(.55,.10,.07),(.07,.16,.42),(.75,.75,.72),(.09,.30,.14)][i%5]; h=V(.09+.08*r.random(),.07+.05*r.random(),.04+.06*r.random()); m.box(q.p(x+r.uniform(-.8,.8),y+r.uniform(-.25,.25),.79+h[2]),q.ax,h,'liso',c,1,1)     # cajas de radios y maletas
for x in(-4.2,0.,4.2): m.tube([q.p(x,0,2.5),q.p(x,0,2.25)],.006,'liso',(.05,.05,.05),5); m.tube([q.p(x,0,2.26),q.p(x,0,2.22),q.p(x,0,2.17),q.p(x,0,2.14)],[.02,.045,.045,.012],'luz',(1.0,.62,.28),8)
m.quad(q.p(QL/2-.1,-QW/2,.15),q.ey*QW*.62,q.ez*2.2,'tela',(.80,.80,.78),.6,1,nrm=q.ex)          # cortina blanca del extremo sur
# ------------------------------------------------------------------ casa colonial de teja y techos rojos al fondo
h=Fr((-15.2,28.6,0),14.5); HL,HW=28.5,9.3; walls(h,HL,HW,0,5.3,'estuco',(.98,.86,.66),2.0,2.2); gable(h,HL,HW,5.3,8.3,.6,'teja',(1,1,1),1.25,.08,1.8,'estuco',(.98,.86,.66)); windows(h,'S',HL,HW,np.linspace(-12,12,8),1.0,1.1,1.35); windows(h,'S',HL,HW,np.linspace(-12,12,8),3.5,1.0,1.1); windows(h,'E',HL,HW,(-2.4,2.4),1.0,1.0,1.3); windows(h,'E',HL,HW,(-2.4,2.4),3.5,1.0,1.1)
for x in(-7.5,0,7.5): d=Fr(h.p(x,-HW/2+1.6),14.5+90); walls(d,2.6,1.7,5.6,7.0,'estuco',(.98,.86,.66),2,2,coll=False); gable(d,2.8,1.9,7.0,7.7,.2,'teja',(1,1,1),1.25,.06,1.5,'estuco',(.98,.86,.66)); windows(d,'W',2.6,1.7,(0,),5.95,.8,.9)
rg=Fr((-39.6,2.6,0),14.2); walls(rg,14.8,11.6,0,2.7,'estuco',(.92,.84,.70),2,2.2); gable(rg,15,11.8,2.7,4.9,.5,'zinc',REDZ,.912,.05,1.8,'estuco',(.92,.84,.70)); windows(rg,'E',14.8,11.6,(-3.4,0,3.4),.95,1.2,1.2)
c1=Fr((-50.1,16.5,0),90); walls(c1,27,2.6,0,2.4,'listones',(1,.9,.8),1,2.2); gable(c1,27,2.8,2.4,3.0,.3,'zinc',REDZ); c2=Fr((-32.1,24.3,0),103.5); walls(c2,28.4,3.2,0,2.5,'estuco',(.92,.84,.70),2,2.2); gable(c2,28.4,3.6,2.5,3.2,.35,'zinc',REDZ)
# cabaña del sureste, con techo metálico a cuatro aguas
cb=Fr((25,-30,0),15); walls(cb,11,7,0,2.6,'estuco',(.80,.66,.50),2,2); hip(cb,11,7,2.6,4.2,.7,'zinc',(.52,.53,.54)); windows(cb,'N',11,7,(-3.6,0,3.6),.95,1.3,1.15); windows(cb,'E',11,7,(-1.8,1.8),.95,1.1,1.1); windows(cb,'W',11,7,(-1.8,1.8),.95,1.1,1.1)
an=Fr((19,-29.2,0),15); walls(an,3.8,7.4,0,2.3,'listones',(1.1,.95,.8),1,2); gable(Fr((19,-29.2,0),105),7.4,4,2.3,2.9,.3,'zinc',(.6,.6,.6))
wh=Fr((29,-67.5,0),5); walls(wh,13,24,0,3.4,'estuco',(.8,.78,.74),2,3); gable(Fr((29,-67.5,0),95),24,13,3.4,5.0,.4,'zinc',(1,1,1)); sh=Fr((11,-51.5,0),29); walls(sh,17,5,0,2.6,'listones',(.8,.7,.6),1,2.5); gable(sh,17,5,2.6,3.5,.4,'zinc',(.7,.7,.68)); st=Fr((-28,-58,0),32); walls(st,31,4,0,2.5,'listones',(.9,.8,.7),1,2.5); gable(st,31,4,2.5,3.1,.4,'zinc',REDZ); w1=Fr((-59.5,15,0),90); walls(w1,24,13,0,3.0,'estuco',(.84,.76,.62),2,3); gable(w1,24,13,3.0,5.4,.5,'teja',(1,1,1),1.25)
# ------------------------------------------------------------------ vallas, troncos, mesa y cosas del césped
def fence(P,h=1.05,mat='liso',tint=(.78,.78,.76),step=2.4,rails=(.5,.95),rr=.045,pr=.055):
    P=np.array(P,float); D=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=int(D[-1]/step); Q=np.stack([np.interp(np.linspace(0,D[-1],n+1),D,P[:,k]) for k in(0,1)],1)
    for a in Q: m.post(a[0],a[1],-.05,h,pr,mat,tint,7)
    for a,b in zip(Q[:-1],Q[1:]):
        for z in rails: m.tube([[*a,z],[*((a+b)/2),z-.008],[*b,z]],rr,mat,tint,6)
        ccap([*a,rails[-1]],[*b,rails[-1]],rr+.02,3); ccap([*a,rails[0]],[*b,rails[0]],rr+.02,3)
    for a in Q: ccap([*a,0],[*a,h],pr,3)
fence([(-75+11*math.cos(a),-17+11*math.sin(a)) for a in np.linspace(0,6.28,40)],1.3,'madera',WARM,2.2,(.45,.85,1.25)); fence([(-13,-31.5),(2,-28.6),(14,-26.2)],1.2,'madera',(.55,.45,.38),2.4,(.4,.75,1.1),.04,.06)
m.tube([(24.5,14.6,.17),(25.1,16.1,.18),(26.0,18.0,.15)],[.19,.18,.15],'corteza_oscura',(.8,.8,.8),9); ccap((24.5,14.6,.17),(26.0,18.0,.15),.18)       # tronco caído de la foto
tb=Fr((32,-9.5,0),20); m.box(tb.p(0,0,.74),tb.ax,(.9,.45,.02),'liso',(.85,.85,.83),1,2); [m.tube([tb.p(sx*.7,sy*.35,0),tb.p(sx*.62,sy*.3,.73)],.018,'liso',(.7,.7,.7),6) for sx in(-1,1) for sy in(-1,1)]; cbox(tb.p(0,0,.4),(.9,.45,.38),tb.yaw,1)
fence([(35.6,-.8),(35.5,8),(35.2,16)],.95,rails=(.45,.87))      # valla blanca: se ve en la foto con sol
an_=np.linspace(0,2*np.pi,25); 
for rr,z0,z1 in((3.4,0,.55),): P=np.stack([np.stack([V(-41.5+rr*math.cos(a),20+rr*math.sin(a),z) for a in an_]) for z in(z0,z1)]); N=np.stack([np.stack([V(math.cos(a),math.sin(a),0) for a in an_])]*2); m.grid(P,N,V(0,0,1),np.dstack([np.tile(an_*rr/2,(2,1)),np.stack([an_*0,an_*0+.3])]),'estuco',(.8,.74,.64)); cbox((-41.5,20,.3),(2.6,2.6,.3),0,1)
# ------------------------------------------------------------------ árboles: (especie, x, y, radio, alto)
T=[]; rng=np.random.default_rng(77)
def tree(sp,x,y,R=None,H=None,rot=None,var=None,tint=None): T.append(dict(sp=sp,x=float(x),y=float(y),R=R,H=H,rot=float(rng.random()*6.283 if rot is None else rot),var=var,tint=float(rng.normal(0,.09) if tint is None else tint)))
A=json.load(open(OUT+'arboles.json'))['spec']
tree('fenx',-17.8,12.2,4.3,6.4); tree('euca',-10.5,22,4.6,21); tree('schi',-1,20.4,4.8,14.5,var=1); tree('schi',7.5,20.0,4.7,15,var=0); tree('schi',41.0,22.4,5.8,21,var=0); tree('shru',-27,17,2,2.6); tree('ever',-29.5,7.5+9,3.0,6); tree('shru',-29.8,-.6,1.6,2.6); tree('broa',-25,22,1.8,4); tree('shru',-21.5,21,1.8,3); tree('ever',-14,23.0,2.6,6.5)
tree('oliv',12.7,30,3,5.2); tree('oliv',19,29,3,5.6); tree('oliv',20,35,2,5); tree('broa',9,50,3.6,10,tint=.25); tree('broa',16,45,3,6); tree('cedr',25,45,4.2,14); tree('cipr',3,37,2.0,14); tree('shru',32,18,2.4,3.4); tree('oliv',32.2,16.8,2.2,3.4); tree('shru',35.4,7.2,2.0,3.0); tree('mato',36.6,8,2,4); tree('shru',33.8,7.6,1.3,2.8)
tree('cedd',37.6,-3.6,4.9,20); tree('zarz',35.6,-9.6,2.0,3.2); tree('oliv',34.0,-13.4,1.7,3); tree('pamp',33.3,5.6); tree('pamp',33.0,4.3); tree('pamp',32.5,20.2); tree('pamp',8.2,24.4); tree('palm',31.0,.7,1.5,None,var=1); T[-1]['s']=.62
tree('pino',45.7,18.0,1.9,10.8,var=1); tree('pino',46.0,13.6,1.9,10.4,var=1); tree('cedr',42.9,10.7,2.0,9.1,var=1)
# palmeras del sur: situadas con el satélite y con las dos fotos (la del 26-07-2026 y la del día de sol); (x, y, radio, alto)
for i,(x,y,R,H) in enumerate([(-13.5,-26.5,3.4,5.2),(-10.5,-26,3.6,5.8),(-7.2,-27.3,3.8,6.0),(-3.6,-27.8,3.4,5.6),(.7,-26.8,3.7,6.1),(3.6,-25.6,3.4,5.3),(7.2,-24.9,3.8,6.2),(12.2,-23.9,3.8,6.4),(14.4,-22.5,3.7,6.5),(17.0,-21.5,3.6,6.0),(19.8,-20.3,3.4,5.6),(22.5,-18.8,3.0,4.9),(25.1,-17.3,2.6,4.2)]): tree('palm',x,y,R,None,var=0); T[-1]['s']=H/A['palm'][0]['H']
tree('palm',29.4,-14.1,1.75,None,var=1); T[-1]['s']=1.0
# hilera de cipreses, cedros y pinos detrás de las palmeras: rumbos, alturas y anchos medidos en las dos fotos
for x,y,R,H,sp,k in [(32.3,-20.2,4.7,16.1,'mcar',0),(29.4,-19.4,3.6,10.8,'mcar',1),(34.4,-17.2,3.3,10.6,'mcar',1),(27.2,-22.1,4.2,17.8,'mcar',2),(26.2,-25.2,3.1,18.6,'pino',0),(23.6,-25.4,2.9,17.4,'pino',0),(22.9,-23.2,3.6,12.2,'mcar',1),(20.5,-24.6,4.8,16.2,'cedr',0),(18.0,-25.9,2.7,17.4,'pino',1),(16.2,-25.4,4.7,15.6,'cedr',0),(14.4,-27.0,4.6,17.0,'mcar',0),(12.4,-26.4,5.3,19.0,'cedr',0),(8.6,-27.4,4.9,16.5,'cedr',0),(5.0,-28.2,4.3,14.6,'mcar',0),(1.2,-29.2,4.4,14.6,'cedr',0),(-2.4,-29.4,3.5,12.4,'mcar',1),(-6,-29.8,4.0,13.0,'cedr',0),(-10,-29.6,3.6,11.5,'mcar',1),(35.5,-24.5,3.8,13,'cedr',0)]: tree(sp,x,y,R,H,var=k)
for x,y,H in [(36.6,-22.4,20.5),(38.2,-24.0,19.5),(34.4,-26.6,20.5),(39.8,-21.0,18)]: tree('popl',x,y,2.0,H)
tree('palm',32.8,14.3,1.6,None,var=1); T[-1]['s']=.92; tree('palm',34.0,9.2,1.2,None,var=1); T[-1]['s']=.66      # palmeras bajas y matas redondas del borde este (foto del 26-07-2026)
for x,y,R,H in [(33.4,13.0,.95,1.25),(33.5,11.7,.9,1.1),(33.7,10.5,.95,1.3)]: tree('shru',x,y,R,H)
tree('zarz',36.8,-12.8,2.6,4.6); tree('zarz',37.4,-16.2,2.6,4.0)
for x,y,R,H,sp in [(-12,-36,6.4,14,'broa'),(-5,-36,5,12,'broa'),(2,-35,2.4,4,'shru'),(6,-36,2.4,4,'shru'),(10,-35,2.5,4,'shru'),(19.5,-36,2,3,'shru'),(-37,-47,7,17,'broa'),(-8,-50,7.4,18,'euca'),(5,-47,5,10,'broa'),(10,-45,4.6,11,'ever'),(16,-45,5,12,'broa'),(20,-41,4,10,'ever'),(26,-42,5.6,10,'broa'),(33,-38,5,10,'schi')]: tree(sp,x,y,R,H)
tree('boug',-10,39,4,5); tree('shru',-30.6,-8,1.4,2.2); [tree('shru',x,y,1.3,1.5) for x,y in((9.5,25.5),(12.8,24.6),(15.6,24.9),(22,24.2),(24.8,23.4),(28.6,22.4))]
def clear(x,y,d): return all((t['x']-x)**2+(t['y']-y)**2>d*d for t in T)
def fill(x0,x1,y0,y1,n,mix,dmin,Hr,test=lambda x,y:True):
    k=0; tr=0
    while k<n and tr<n*30:
        tr+=1; x,y=rng.uniform(x0,x1),rng.uniform(y0,y1)
        if not test(x,y) or not clear(x,y,dmin): continue
        sp=str(rng.choice(list(mix),p=np.array(list(mix.values()))/sum(mix.values()))); H=rng.uniform(*Hr); 
        if sp in('popl',): H*=1.05; R=H*.115
        elif sp in('cipr',): R=H*.18
        elif sp in('cedr',): R=H*.25
        elif sp in('pino',): R=H*.18
        elif sp in('zarz',): H=rng.uniform(3.4,6.4); R=H*.60
        elif sp in('euca',): H*=1.25; R=H*.22
        elif sp in('mato','shru'): H=rng.uniform(2,4.2); R=H*.62
        elif sp in('pamp','palm'): R=None; H=None
        else: H*=.75; R=H*.36
        tree(sp,x,y,R,H); k+=1
# soto de álamos al este (en invierno, sin hojas): lo que se ve al fondo en las fotos
fill(41.5,56,-14,42,84,dict(popl=.97,pino=.015,cedr=.015),1.6,(14,19)); [tree('popl',41.2+rng.normal(0,.5),y+rng.normal(0,.6),1.7,rng.uniform(14,18)) for y in np.arange(-13,42,3.4) if clear(41.2,y,1.2)]; [tree('zarz',43.2+rng.normal(0,.6),y+rng.normal(0,.5),2.5,rng.uniform(3.2,5.4)) for y in np.arange(-15,42,2.4)]; fill(42,56,-14,42,95,dict(zarz=.62,mato=.24,shru=.14),1.6,(2,4)); fill(41,52,40,66,22,dict(popl=.7,ever=.3),2.2,(10,15))
fill(60,105,-30,8,44,dict(ever=.3,broa=.45,popl=.25),3.8,(6,9.5)); fill(60,110,20,70,46,dict(ever=.3,broa=.45,popl=.25),4,(6,10)); fill(38,75,-76,-31,56,dict(ever=.35,broa=.35,cedr=.3),3.6,(8,12)); fill(-45,8,41,74,70,dict(broa=.35,ever=.3,euca=.15,cipr=.1,cedr=.1),3.6,(8,16)); fill(6,50,52,86,58,dict(broa=.35,ever=.3,cedr=.15,popl=.2),3.8,(9,16))
fill(-97,-84,-60,60,55,dict(euca=.4,cipr=.35,ever=.25),3,(13,20)); fill(-60,30,-105,-72,60,dict(broa=.4,ever=.35,euca=.25),4.5,(9,17)); fill(-84,-40,-75,-60,22,dict(broa=.6,ever=.4),4.5,(8,14)); fill(-84,-55,34,70,26,dict(broa=.5,ever=.3,euca=.2),4.5,(8,15))
# relleno lejano hasta 260 m, dispersado
def far(x,y): rr=math.hypot(x,y); return rr>112 and not(-6<y+.42*(x-60)+4<9 and x>40)
fill(-260,260,-230,230,560,dict(broa=.34,ever=.30,euca=.18,popl=.10,cedr=.08),6.5,(9,19),far)
# ------------------------------------------------------------------ suelo: R verdor · G tierra · B grava/calle · A hojarasca
S=1024; EXT=128.0; px=lambda x,y:((x+EXT)/(2*EXT)*S,(EXT-y)/(2*EXT)*S)
def poly(im,P,v): cv2.fillPoly(im,[np.round(np.array([px(*p) for p in P])*16).astype(np.int32)],v,cv2.LINE_AA,4)
def line(im,P,w,v): cv2.polylines(im,[np.round(np.array([px(*p) for p in P])*16).astype(np.int32)],False,v,int(max(1,round(w/(2*EXT)*S))),cv2.LINE_AA,4)
gr=np.zeros((S,S),np.float32); di=gr.copy(); gv=gr.copy(); li=np.ones_like(gr)
LAWN=[(-14.2,-24.6),(-20.2,-1.6),(-19.2,2.6),(-22.4,15.6),(-14.5,20.5),(-4,22.5),(6,26),(8,40),(9,56),(27,55),(30,40),(31.8,24),(33.6,12),(34.2,1),(33.2,-7),(32,-14),(27.5,-16.2),(18,-18.4),(10,-20.6),(2,-22.6),(-7,-24.4)]
poly(gr,LAWN,1.); poly(li,LAWN,0.); poly(gr,[(-31,19.5),(-29,12),(-24,16),(-14,21),(-2,24),(4,27),(0,27.2),(-28,20)],.8); poly(di,[(-34,-4),(-52,-6),(-60,-40),(-28,-52),(-14.5,-31),(-26,-34)],1.); poly(di,[(-66,-6),(-92,-6),(-92,-30),(-60,-30)],.9); poly(di,[(-47,4),(-36,8),(-34,28),(-48,30)],.55); line(di,[(38,4),(38.2,22),(37.6,44),(34,62)],3.2,1.); line(di,[(53,8),(53,40),(52,66)],5.,.9); line(di,[(53,14),(70,13),(100,12),(128,8)],5.,.9); poly(gv,[(30.5,-5.5),(42,-5),(44,-34),(31,-35)],.8); poly(li,[(30.5,-5.5),(42,-5),(44,-34),(31,-35)],.25); line(gv,[(-62,-38),(-20,-39),(10,-38),(30,-33),(45,-27),(75,-15),(128,3)],5.4,1.); poly(gr,[(60,20),(128,16),(128,60),(60,66)],.75); poly(gr,[(-84,34),(-128,34),(-128,128),(-60,128)],.7); poly(gr,[(-128,-128),(30,-128),(-20,-80),(-128,-60)],.6)
bl=lambda a,s:cv2.GaussianBlur(a,(0,0),s); li=np.clip(li-di-gv,0,1)*(1-np.clip(gr,0,1)); gr,di,gv,li=[bl(a,2.2) for a in(gr,di,gv,li)]
sys.path.insert(0,'/home/claude/sim/env'); import tex
yy,xx=np.mgrid[0:S,0:S]; X=xx/S*2*EXT-EXT; Y=EXT-yy/S*2*EXT
n1=tex.fbm(301,2.0,2,30); n2=tex.fbm(302,1.5,18,200); n3=tex.fbm(303,1.2,60,500); lush=.56+.15*n1+.13*n2+.06*n3
def blob(x,y,r,a): return a*np.exp(-((X-x)**2+(Y-y)**2)/(2*r*r))
lush+=blob(-6,17,5,.25)+blob(6,17,6,.25)+blob(-16,-20,6,.12)+blob(26,14,6,.10)-blob(8,-4,9,.05)-blob(18,-15,6,.02)-blob(-9,2,6,.05)   # más verde a la sombra de los árboles, más seco donde se pisa
# desgaste bajo las puertas y junto al quincho
for x,y,rr,a in((-19.6,8,2.6,.35),(-18.6,4,2,.25),(9.9,-19.6,1.0,.16),(4.3,6.3,1.0,.18),(-9.3,-10.4,1.1,.16),(21.4,8,1.1,.18),(15.3,8.7,1.4,.22)): di=di+blob(x,y,rr,a); lush-=blob(x,y,rr*1.6,.3)
R_=np.clip(lush,0,1); im=np.dstack([R_,np.clip(di,0,1),np.clip(gv,0,1),np.clip(li,0,1)]); 
Image.fromarray(np.round(np.dstack([im[...,0],im[...,1],im[...,2]])*255).astype(np.uint8)).save(OUT+'tex/suelo_a.webp',quality=92,method=5); Image.fromarray(np.round(im[...,3]*255).astype(np.uint8)).save(OUT+'tex/suelo_b.webp',quality=90,method=5)
# ------------------------------------------------------------------ salida
v,i=m.pack(); open(OUT+'sitio_v.bin','wb').write(v.tobytes()); open(OUT+'sitio_i.bin','wb').write(i.tobytes()); out=[]
for t in T:
    sp=t['sp']; vs=A[sp]; k=t['var'] if t['var'] is not None else int(rng.integers(len(vs))); a=vs[k]; H=t['H'] or a['H']; sz=t.get('s') or H/a['H']; sxy=(t['R']/a['R']) if t['R'] else sz*(1+rng.normal(0,.05)); out.append([sp,k,round(t['x'],2),round(t['y'],2),round(t['rot'],3),round(sxy,3),round(sz,3),round(t['tint'],3)])
    if math.hypot(t['x'],t['y'])<115:
        H=a['H']*sz; R=a['R']*sxy
        if sp in('shru','mato','zarz','boug','pamp','oliv'): COL.append([2,5,t['x'],t['y'],H*.5,R*.85,R*.85,H*.5,1.6,0,0,.5]); 
        if sp in('oliv','schi','broa','ever','euca','popl','cedr','cipr','pino','seco','mcar','cedd'):
            rt={'popl':.12,'euca':.24,'schi':.26,'broa':.22,'ever':.2,'cedr':.2,'cipr':.13,'pino':.2,'seco':.18,'oliv':.13,'mcar':.24,'cedd':.27}[sp]*max(.6,min(1.3,H/14)); COL.append([0,4,t['x'],t['y'],0,t['x'],t['y'],H*.72,rt,0,1,.6])
            if sp not in('seco','popl'): zb={'schi':.22,'broa':.30,'ever':.22,'euca':.22,'cedr':.08,'cipr':.05,'pino':.25,'oliv':.3,'mcar':.04,'cedd':.05}[sp]*H; COL.append([2,5,t['x'],t['y'],(zb+H)/2,R*.8,R*.8,(H-zb)/2,1.2,0,0,.5])
        if sp in('palm','fenx'): zt={'palm':.9,'fenx':2.6}[sp]*sz if k==0 or sp=='fenx' else .55*sz; COL.append([0,4,t['x'],t['y'],0,t['x'],t['y'],zt,.40*sxy,0,1,.7]); COL.append([2,5,t['x'],t['y'],zt+.25*R,R*.62,R*.62,R*.42,1.5,0,0,.5])
json.dump(dict(nv=len(v),ni=len(i),arboles=out,col=[[round(float(z),3) for z in c] for c in COL],ext=EXT),open(OUT+'sitio.json','w'),separators=(',',':')); from collections import Counter
print('vértices',len(v),'triángulos',len(i)//3,'árboles',len(out),Counter(o[0] for o in out).most_common(20),'colisionadores',len(COL))
