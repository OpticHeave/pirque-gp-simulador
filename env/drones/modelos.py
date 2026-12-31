"""Mallas de los cuatro drones de delaCasa y de sus palas, a partir de sus propios archivos (STL, planos y DXF).
Salida: assets/drones.bin y assets/drones.json. Ejes del cuerpo: x delante, y izquierda, z arriba; origen en el centro de gravedad.
   /home/claude/bvenv/bin/python env/drones/modelos.py [FOX STB5 TT TTHD]"""
import sys, os, json, math, time, numpy as np
A=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,A); RAIZ=os.path.abspath(A+'/../..')
import bpy, bl, mapbox_earcut, fast_simplification as fsm
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from shapely.geometry import Polygon, Point, LineString, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.affinity import rotate, translate, scale as esc
S=bl.S
# ---------------------------------------------------------------- materiales: (material de la aplicación, tinte lineal)
MT=dict(cf=(34,(.030,.031,.034)),tpu=(36,(.50,.016,.014)),tpua=(36,(.014,.075,.40)),tput=(36,(.007,.20,.185)),rojo=(31,(.55,.02,.02)),negro=(31,(.045,.045,.05)),sep=(31,(.05,.05,.055)),acero=(31,(.62,.62,.64)),cobre=(31,(.62,.24,.08)),lam=(30,(.05,.05,.055)),iman=(31,(.45,.45,.47)),
  camp=(31,(.03,.03,.034)),basen=(31,(.03,.03,.034)),cable=(30,(.014,.014,.016)),cabler=(30,(.45,.016,.014)),goma=(30,(.02,.02,.02)),pcb=(30,(.010,.012,.016)),chip=(30,(.022,.022,.025)),oroc=(31,(.70,.50,.18)),vid=(33,(.03,.04,.10)),
  plas=(30,(.02,.02,.022)),lipo=(38,(.022,.023,.027)),celda=(31,(.10,.103,.113)),etiq=(30,(.55,.56,.58)),etiqr=(30,(.55,.03,.02)),correa=(30,(.018,.018,.020)),xt=(30,(.70,.40,.02)),cond=(30,(.02,.025,.06)),casco=(30,(.022,.023,.026)),teal=(31,(.012,.34,.30)),rosa=(31,(.62,.03,.12)),oro=(31,(.80,.45,.10)))
class Mats: pass
M=Mats()
def materiales():
    for k in MT: setattr(M,k,bpy.data.materials.new(k))
_t=bl.torno; _c=bl.caja
def torno(n,perf,m,par=None,seg=96,ang=30):
    r=max(p[0] for p in perf); return _t(n,perf,m,par,seg if seg<=8 else int(np.clip(12+2.6*r,14,56))//2*2,ang)
def caja(n,c,d,m,par,b=.15):
    o=_c(n,c,d,m,par,b if max(d)>4.2 and n!='iman' and n!='z' else 0)
    if o.modifiers and max(d)<9: o.modifiers[0].segments=1
    return o
bl.torno=torno; bl.caja=caja
def tubo(n,pts,r,m,par):
    P=[Vector(p) for p in pts]; K=len(P); Q=[]
    for i in range(K-1):
        a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,K-1)]; k=max(1,min(7,int(math.degrees(((b-a) if i else (c-b)).angle(c-b,0)+((d-c) if i<K-2 else (c-b)).angle(c-b,0))/14)+1)) if K>2 else 1
        for q in range(k): t=q/k; Q.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    Q.append(P[-1]); N=10 if r>.8 else 7; V=[];F=[]; x=None
    for i,q in enumerate(Q):
        d=(Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)]).normalized(); x=d.orthogonal().normalized() if x is None else (x-d*x.dot(d)).normalized(); y=d.cross(x); V+=[q+(x*math.cos(2*math.pi*j/N)+y*math.sin(2*math.pi*j/N))*r for j in range(N)]
    for i in range(len(Q)-1): F+=[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j) for j in range(N)]
    F+=[tuple(range(N))[::-1],tuple((len(Q)-1)*N+j for j in range(N))]; return bl.mesh_obj(n,[tuple(v*S) for v in V],F,m,par,ang=50)
bl.tubo=tubo; _to=bl.tornillo
def tornillo(n,x,y,z,m,par,r=1.9,h=1.25,up=1):
    P=[(.72,.35*h),(.75,h*.98)]+[(.75+(r-.75)*math.sin(a),h*.18+h*.8*math.cos(a)) for a in np.linspace(.3,math.pi/2,4)]+[(r,0)]; o=_t(n,P,m,par,14,40); _t(n+'h',[(.02,.32*h),(.74,.35*h)],m,o,6,30); o.location=(x*S,y*S,z*S)
    if up<0: o.rotation_euler=(math.pi,0,0)
    return o
bl.tornillo=tornillo
def bisel(c,d):
    """vértices de un anillo cerrado desplazados d hacia el lado del material (anillo exterior antihorario, interior horario)"""
    e=np.roll(c,-1,0)-c; e/=np.linalg.norm(e,axis=1)[:,None]+1e-9; n=np.c_[-e[:,1],e[:,0]]; m=n+np.roll(n,1,0); m/=np.maximum((m*m).sum(1)/2,.35)[:,None]; return c+m*d
def prisma(polis,h,bis=.1,z=0,tol=.05):
    """vértices y caras de una placa de grueso h con las aristas matadas; polis: polígonos de shapely (mm)"""
    V=[];F=[];n0=0
    for g in polis:
        g=orient(g.simplify(tol),1.); An=[np.array(r.coords)[:-1] for r in [g.exterior,*g.interiors]]; An=[a for a in An if len(a)>2]; ins=[bisel(a,bis) for a in An]; P=np.concatenate(ins); Q=np.concatenate(An); k=len(P); T=mapbox_earcut.triangulate_float64(P,np.cumsum([len(a) for a in An]).astype(np.uint32)).reshape(-1,3).astype(int); u=P[T]; e1,e2=u[:,1]-u[:,0],u[:,2]-u[:,0]; ar=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; T[ar<0]=T[ar<0][:,::-1]
        V+=[np.c_[P,np.full(k,z+h)],np.c_[Q,np.full(k,z+h-bis)],np.c_[Q,np.full(k,z+bis)],np.c_[P,np.full(k,z)]]; F+=[tuple(n0+t) for t in T]+[tuple(n0+3*k+t[::-1]) for t in T]; q=0
        for a in An:
            l=len(a)
            for i in range(l):
                i0,i1=q+i,q+(i+1)%l
                for c in range(3): F.append((n0+c*k+i0,n0+(c+1)*k+i0,n0+(c+1)*k+i1,n0+c*k+i1))
            q+=l
        n0+=4*k
    return np.concatenate(V),F
def curva(n,g,h,m,par,z=0,bis=.12):
    """placa de shapely (mm) de grueso h con la cara de abajo en z"""
    V,F=prisma([p for p in ([g] if g.geom_type=='Polygon' else g.geoms) if p.area>.5],h,bis,z); return malla(n,V,F,m,par,28)
def _curva(n,polys,h,m,par,bis=.1,res=1): V,F=prisma([Polygon(p['ext'],p['ints']) for p in polys],h,bis,-h/2,.03); return malla(n,V,F,m,par,28)
bl.curva=_curva
def malla(n,V,F,m,par=None,ang=35): return bl.mesh_obj(n,np.asarray(V)*S,F,m,par,ang=ang)
def stl(f,quedan=None):
    b=open(f'{A}/stl/{f}.stl','rb').read(); k=int.from_bytes(b[80:84],'little'); a=np.frombuffer(b[84:],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]),count=k); v=a['v'].reshape(-1,3).astype(float); u,i=np.unique(np.round(v,3),axis=0,return_inverse=True); f=i.reshape(-1,3); f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    if quedan and len(f)>quedan: u,f=fsm.simplify(u.astype(np.float32),f.astype(np.uint32),target_count=quedan,agg=4)
    return np.asarray(u,float),np.asarray(f)
def agujeros(f,eje,val,tol=.03):
    """bucles de borde de la cara plana eje = val del STL entero: [(centro 2D, radio, coordenadas)]"""
    b=open(f'{A}/stl/{f}.stl','rb').read(); k=int.from_bytes(b[80:84],'little'); t=np.round(np.frombuffer(b[84:],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]),count=k)['v'].astype(float),3); q=t[(np.abs(t[:,:,eje]-val)<tol).all(1)]; o=[i for i in range(3) if i!=eje]; E={}
    for tr in q:
        for a,c in ((0,1),(1,2),(2,0)):
            p,r=tuple(tr[a][o]),tuple(tr[c][o])
            if (r,p) in E: del E[(r,p)]
            else: E[(p,r)]=1
    nx=dict(E); nx={a:c for a,c in E}; L=[]
    while nx:
        s=next(iter(nx)); c=[s]; k=nx.pop(s)
        while k in nx: c.append(k); k=nx.pop(k)
        c=np.array(c); 
        if len(c)>7: L.append((((c.min(0)+c.max(0))/2),float(np.ptp(c,axis=0).mean()/2),c))
    return L
def hexag(r,a=0): return Polygon([(r*math.cos(a+k*math.pi/3),r*math.sin(a+k*math.pi/3)) for k in range(6)])
def suave(g,r): return g.buffer(r).buffer(-2*r).buffer(r)
def tornillos(par,pts,z,r=2.7,h=1.6,up=1):
    for x,y in pts: bl.tornillo('t',x,y,z,M.negro,par,r,h,up)
def cable(par,P,r,m): bl.tubo('cable',P,r,m,par)
# ---------------------------------------------------------------- piezas comunes
def motor14(par,x,y,z,campana,base,tipo='1404',k=1.,kz=1.,ang=0,nut=False):
    h=bl.empty('mot',par); h.location=(x*S,y*S,z*S); M.basen_=M.basen; M.basen=base; e,rot,q=bl.motor(tipo,M,campana,h,'m'); M.basen=M.basen_; e.scale=(k,k,kz); e.rotation_euler=(0,0,ang); H=q['z1']*kz
    if nut:   # eje de 5 mm y tuerca
        torno('eje',[(.01,H-2),(2.45,H-2),(2.45,H+13.2),(2.1,H+13.6),(.01,H+13.6)],M.acero,h); torno('tuerca',[(2.45,H+7.2),(4.35,H+7.2),(4.6,H+7.7),(4.6,H+11.6),(4.2,H+12.1),(2.45,H+12.1)],M.negro,h,6,20)
    return H
def camara(par,p,t,k=1.):
    """Nano 90 V2: caja de 14 y objetivo de 13,3 con el cristal en p mirando t grados hacia arriba"""
    e=bl.empty('cam',par); e.location=[v*S for v in p]; e.rotation_euler=(0,math.radians(90-t),0); caja('cuerpo',(0,0,-14.5),(13.6,13.6,8),M.plas,e,.5); torno('barril',[(5.2,-11),(5.2,-4),(6.6,-3.6),(6.6,-.5),(6.2,-.1),(5.5,-.1),(5.2,-.7)],M.plas,e); torno('vid',[(.01,.1)]+[(5.3*math.sin(a),.1-1.3*(1-math.cos(a))) for a in np.linspace(.12,1.45,8)],M.vid,e)
def celda(par,x,t,w,r,nu=11,nv=25):
    """canto de una celda de bolsa: abombado y con las arrugas del aluminio"""
    u,v=np.meshgrid(np.linspace(-1,1,nu),np.linspace(-1,1,nv),indexing='ij'); g=r.normal(size=(4,9)); a=(u+1)*1.5; b=(v+1)*4; i=np.minimum(a.astype(int),2); j=np.minimum(b.astype(int),7); f=a-i; k=b-j; f=f*f*(3-2*f); k=k*k*(3-2*k)
    o=(g[i,j]*(1-f)+g[i+1,j]*f)*(1-k)+(g[i,j+1]*(1-f)+g[i+1,j+1]*f)*k; z=-.15+1.0*(1-np.abs(u)**2.4)+.13*o*(1-np.abs(u)**4)
    V=np.stack([x+u*t/2*.985,v*w/2,z],-1).reshape(-1,3); q=lambda i,j: i*nv+j; F=[(q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)) for i in range(nu-1) for j in range(nv-1)]; malla('celda',V,F,M.celda,par,80)
def tapa_bat(par,x,y,z,b,h,n,s):
    """extremo de la pila: la funda retráctil doblada hacia dentro y, en el hueco, los cantos de las n celdas (detrás, la placa de los cables)"""
    e=bl.empty('tapa',par); e.location=(x*S,y*S,z*S); e.rotation_euler=(0,math.radians(90*s),0); r=lambda p,q,k: box(-p/2,-q/2,p/2,q/2).buffer(-k).buffer(k)
    curva('funda',r(h-1.2,b-1.2,min(3.,h*.15)).difference(r(h*.70,b*.76,min(3.6,h*.17))),1.1,M.lipo,e,.55,.3)
    if s>0:
        for k in range(n): celda(e,(k-(n-1)/2)*(h-2)/n,(h-2)/n,b-4,np.random.default_rng(40+k))
    else: caja('placa',(0,0,.2),(h-4,b-4,.9),M.goma,e,.2)
def bateria(par,c,L,m=None,strap=True,eti=M):
    x,y,z=c; a,b,h=L; [tapa_bat(par,x+s*a/2,y,z,b,h,6 if a>70 else 3,s) for s in (1,-1)]; caja('lipo',c,L,m or M.lipo,par,min(3.,h*.16)); caja('eti',(x+a*.02,y,z),(a*.62,b+.16,h*.60),M.etiq,par,.3); caja('eti2',(x+a*.02,y,z-h*.12),(a*.62+.1,b+.26,h*.13),M.etiqr,par,.0)
    if strap:
        for dx in ([0] if a<70 else [-14,14]): caja('correa',(x+dx,y,z+.4),(12 if a<70 else 15,b+1.4,h+1.4),M.correa,par,.7)
    cable(par,[(x-a/2+2,y+3,z+h*.2),(x-a/2-5,y+3.4,z+h*.35),(x-a/2-8,y+2,z+h*.62)],1.3 if a<70 else 1.9,M.cabler); cable(par,[(x-a/2+2,y-3,z+h*.2),(x-a/2-5,y-3.4,z+h*.35),(x-a/2-8,y-2,z+h*.62)],1.3 if a<70 else 1.9,M.cable)
def xt(par,p,k=1.): caja('xt',p,(16*k,8*k,10*k),M.xt,par,.9)
def placa_el(par,z,L=31,giro=0,semilla=1,usb=True):
    e=bl.empty('pcb',par); e.location=(0,0,z*S); e.rotation_euler=(0,0,math.radians(giro)); g=box(-L/2,-L/2,L/2,L/2).buffer(-2).buffer(2)
    for x in(-1,1):
        for y in(-1,1): g=g.difference(Point(x*12.75,y*12.75).buffer(1.6))
    curva('p',g,1.2,M.pcb,e,0,.05); r=np.random.default_rng(semilla)
    for x,y,a,b,h in [(0,0,7,7,.9),(-8,5,4.4,4.4,.8),(8,5,4.4,4.4,.8),(-8,-6,4.4,4.4,.8),(8,-6,4.4,4.4,.8),(0,9.5,3,2,1.2),(3.8,9.6,2,1.2,.8),(-4,-9.6,5,2.2,1.6)]: _c('c',(x,y,1.2+h/2),(a,b,h),M.chip,e,0)
    for q in range(30): x,y=r.uniform(-L/2+2,L/2-2,2); _c('r',(x,y,1.42),(1.0,.55,.45),M.oroc if q%3 else M.acero,e,0)
    for q in range(8): _c('pad',(-L/2+.8,-9+q*2.4,1.22),(1.3,1.5,.12),M.oroc,e,0)
    if usb: _c('usb',(0,-L/2+2.4,2.6),(8.6,6.4,2.8),M.acero,e,0)
    return e
def goma(par,z,h,giro=0,d=12.75):
    c,s=math.cos(math.radians(giro)),math.sin(math.radians(giro))
    for x in(-1,1):
        for y in(-1,1): torno('g',[(.9,0),(2.2,.2),(2.2,h-.2),(.9,h)],M.goma,par).location=((x*c-y*s)*d*S,(x*s+y*c)*d*S,z*S)
def cables_motor(par,ax,ay,z,r0,r1,w,r=.55,h=1.2):
    for sx in(1,-1):
        for sy in(1,-1):
            l=math.hypot(ax,ay); u=np.array([sx*ax,sy*ay])/l; t=np.array([-u[1],u[0]])
            for j in(-1,0,1):
                f=lambda q,o,zz:(u[0]*q+t[0]*o,u[1]*q+t[1]*o,zz); cable(par,[f(r1,j*w,z+h+.8),f(r1-4,j*w*.9,z+r),f((r0+r1)/2,j*w*.8,z+r),f(r0+2,j*w*.9,z+r),f(r0-4,j*w*1.4,z+h+2.4)],r,M.cable)
# ---------------------------------------------------------------- Foxiño (r19c, 3 pulgadas): frame del DXF y canopy FGCan 52,5
def fox():
    G=json.load(open(A+'/gr.json')); R=bl.empty('FOX'); HC,TP=G['HC'],G['TP']; Z=G['Z_PT']+G['TPAD']; ax=G['M']
    for p in G['parts']:
        if p['kind']=='cyl': continue
        e=bl.empty(p['name'],R); V,F=prisma([Polygon(q['ext'],q['ints']) for q in p['poly']],p['h'],.08,-p['h']/2); o=malla('p',V,F,M.cf,e,28)
        if p['kind']=='plate': o.location=(0,0,(p['z0']+p['h']/2)*S)
        else: a=math.radians(p['ang']); ca,sa=math.cos(a),math.sin(a); ox,oy=p['org']; o.matrix_local=Matrix(((ca,0,sa,ox*S),(sa,0,-ca,oy*S),(0,1,0,0),(0,0,0,1)))
    for x,y,_ in G['so']:
        torno('sep',[(1.1,0),(1.9,0),(2,.15),(2,HC-.15),(1.9,HC),(1.1,HC)],M.sep,R).location=(x*S,y*S,0); bl.tornillo('tb',x,y,-TP,M.negro,R,up=-1); z=HC+TP
        torno('lim',[(1.2,0),(2.5,.1),(2.5,2.0),(1.2,2.0)],M.rojo,R).location=(x*S,y*S,z*S); torno('ara',[(1.2,2.0),(4.2,2.0),(4.5,2.25),(4.5,2.55),(4.2,2.8),(1.2,2.7)],M.rojo,R).location=(x*S,y*S,z*S); bl.tornillo('ta',x,y,z+2.7,M.negro,R)
    V,F=stl('canopy',9000); malla('canopy',V+[0,0,HC+TP],F,M.tpu,R,32); c=np.array([9.2,0,HC+TP+17.5]); t=52.5; camara(R,c+3.6*np.array([math.cos(math.radians(t)),0,math.sin(math.radians(t))]),t)
    goma(R,.2,2.0,45); placa_el(R,2.2,33,45,1); goma(R,3.5,4.0,45); placa_el(R,7.4,31,45,2,False)
    for sx in(1,-1):
        for sy in(1,-1):
            motor14(R,sx*ax,sy*ax,Z,M.camp,M.rosa,ang=math.atan2(sy,sx)); tornillos(R,[(sx*ax+4.5*a,sy*ax+4.5*b) for a,b in((1,0),(-1,0),(0,1),(0,-1))],min(p['z0'] for p in G['parts'] if p['name'].startswith('pad_inf')),1.9,1.2,-1)
    cables_motor(R,ax,ax,G['Z_PT']-3.4,20,50,1.25,.5,3.0)
    bateria(R,(0,0,-TP-1.2-8.5),(62,30,17)); cable(R,[(-15,4,4),(-24,5,2),(-33,3,-3)],1.3,M.cabler); cable(R,[(-15,-1,4),(-24,-1,2),(-33,0,-3)],1.3,M.cable); xt(R,(-38,1,-6),.62); torno('cond',[(.01,0),(4.,0),(4.1,.3),(4.1,11.6),(3.9,12),(.01,12)],M.cond,R).matrix_local=Matrix.Translation((-20*S,-9*S,5.5*S))@Matrix.Rotation(math.pi/2,4,'X')
    antena(R,(-17.6,0,35.5),(-.48,0,.88),40); return Z+13.1+2.2,(ax,ax),dict(Z=Z,h=9.7)
def antena(par,p,d,l,punta=True):
    d=np.array(d)/np.linalg.norm(d); p=np.array(p); cable(par,[p,p+d*l*.5,p+d*l],.9,M.cable)
    if punta: o=torno('ant',[(.01,0),(1.9,.2),(2.1,1),(2.1,l*.42),(1.6,l*.45),(.01,l*.46)],M.plas,par); o.matrix_local=Matrix.Translation(Vector((p+d*l*.6)*S))@Vector(d).to_track_quat('Z','X').to_matrix().to_4x4()
# ---------------------------------------------------------------- STB5
def stb5():
    G=json.load(open(A+'/stb5.json')); R=bl.empty('STB5'); a=66.82; post=[(x,y) for x in(24.96,-24.96) for y in(10.75,-10.75)]
    br=Polygon(*G['brazo']).simplify(.06); raiz=Polygon([(18.6,17.0),(30.8,10.4),(20,4),(4,2.2),(2.2,4),(5,16.9)]); br=unary_union([br,raiz]).buffer(.4).buffer(-.4); br=br if br.geom_type=='Polygon' else max(br.geoms,key=lambda g:g.area)
    for sx in(1,-1):
        for sy in(1,-1): curva('brazo',esc(br,sx,sy,origin=(0,0)).buffer(0),5,M.cf,R,3,.25)
    for x,y in post: br=br
    cuerpo=suave(unary_union([box(-22,-16.6,22,16.6)]+[Point(p).buffer(5.6) for p in post]+[box(-25,-12,25,12)]),2.5); cuerpo=cuerpo.difference(Point(41.5,0).buffer(14)).difference(Point(-41.5,0).buffer(14)); tal=lambda P,r:unary_union([Point(p).buffer(r) for p in P])
    ran=unary_union([rotate(box(-3.4,-1.,3.4,1.).buffer(.6),ang,origin=(0,0)).buffer(0) if False else translate(rotate(box(-3.0,-.9,3.0,.9).buffer(.7),ang,origin=(0,0)),x,y) for x,y,ang in((17,6,-45),(17,-6,45),(-17,6,45),(-17,-6,-45))]); nido=tal([(10.5,9.9),(10.5,-9.9),(-10,9.9),(-10,-9.9)],2.9)
    base=cuerpo.difference(ran).difference(nido).difference(tal([(0,0)],2.2)); curva('base',base,3,M.cf,R,0,.2); media=cuerpo.difference(ran).difference(tal([(10.5,9.9),(10.5,-9.9),(-10,9.9),(-10,-9.9)],1.6)).difference(tal([(0,0)],2.2)); curva('media',media,3,M.cf,R,8,.2)
    pl=Polygon(*G['placa']); orejas=unary_union([Polygon([(12,s*16.2),(20.4,s*15.4),(26.5,s*14.6),(29.3,s*11.5),(28.6,s*8),(24.5,s*6.2),(19,s*6.4),(14,s*4.6)]) for s in(1,-1)]); pl=unary_union([Polygon(pl.exterior,[i for i in pl.interiors if not any(Polygon(i).contains(Point(p)) for p in post)]),orejas.difference(unary_union([Polygon(i).buffer(.05) for i in pl.interiors]))]).buffer(.5).buffer(-.9).buffer(.4).difference(tal(post,1.6)); curva('placa',pl,2,M.cf,R,34,.2)
    for x,y in post: torno('poste',[(1.5,0),(2.35,0),(2.5,.15),(2.5,22.85),(2.35,23),(1.5,23)],M.sep,R).location=(x*S,y*S,11*S)
    tornillos(R,post[:2],38.0,2.75,1.7); tornillos(R,post[2:],36.0,2.75,1.7); tornillos(R,post,.2,2.75,.9,-1); tornillos(R,[(6.4,0),(-6.4,0)],.2,2.75,.9,-1)
    V,F=stl('stb5_n53',7000); c=agujeros('stb5_n53',1,0.0); c=[q for q in c if 2.<q[1]<3.6]; hx=np.mean([q[0][0] for q in c]); hz=np.mean([q[0][1] for q in c]); W=np.c_[24.96-(V[:,2]-hz),-(V[:,0]-hx),V[:,1]+11]; malla('pod',W,F,M.tput,R,32)
    t=math.radians(53); d=np.array([math.cos(t),0,math.sin(t)]); k=W@d; b=W[k>k.max()-.25]; p=(b.min(0)+b.max(0))/2; print('  aro del pod STB5:',p.round(1),'agujeros',len(c),round(hx,2),round(hz,2)); camara(R,p+d*.1,53)
    V,F=stl('stb5_aleta',11000); c=[q for q in agujeros('stb5_aleta',1,V[:,1].min()) if 1<q[1]<2.6]; hx=np.mean([q[0][0] for q in c]); hz=np.mean([q[0][1] for q in c]); print('  aleta: agujeros',[(q[0].round(1).tolist(),round(q[1],2)) for q in c]); W=np.c_[24.96-(V[:,2]-hz),-(V[:,0]-hx),V[:,1]-V[:,1].min()+36]; malla('aleta',W,F,M.tput,R,30)   # delante, con el hueco hacia la cámara: así va en el de delaCasa y en el plano de montaje de STB5-POST.webp
    curva('esc',box(-21,-18,21,18).buffer(-2).buffer(2),1.6,M.pcb,R,15,.05); rg=np.random.default_rng(3)
    for sx in(1,-1):
        for sy in(1,-1):
            for q in range(3): _c('mos',(sx*(5+q*5.6),sy*12.6,17.2),(4.9,5.6,1.1),M.chip,R,0)
    for q in range(40): x,y=rg.uniform(-19,19),rg.uniform(-8,8); _c('r',(x,y,16.9),(1.2,.7,.6),M.oroc if q%3 else M.acero,R,0)
    goma(R,11,4,0,10.); goma(R,16.8,4.2,0,10.); placa_el(R,21.2,30,0,5); goma(R,22.6,4,0,10.); placa_el(R,27.0,31,0,6,False)
    ca=(M.camp,M.basen)
    for sx in(1,-1):
        for sy in(1,-1):
            H=motor14(R,sx*a,sy*a,8,M.camp,M.oro,'1404',1.45,1.95,math.atan2(sy,sx)+.4,True); tornillos(R,[(sx*a+8,sy*a+.6*sy),(sx*a-8,sy*a-.6*sy)],3.1,2.75,1.7,-1)
            torno('banda',[(13.95,8+5.3),(14.02,8+5.4),(14.02,8+6.3),(13.95,8+6.4)],M.oro,R).location=(sx*a*S,sy*a*S,0)
    cables_motor(R,a,a,8,30,80,1.9,.85,1.6)
    bateria(R,(-2,0,-2-19),(76,38,37)); caja('almohada',(-2,0,-1),(60,24,2),M.goma,R,.3); torno('cond',[(.01,0),(4.9,0),(5.,.3),(5.,19.6),(4.8,20),(.01,20)],M.cond,R).matrix_local=Matrix.Translation((-31*S,10*S,17*S))@Matrix.Rotation(math.pi/2,4,'X')
    cable(R,[(-18,5,17),(-30,5,15),(-40,4,8),(-46,3,-3)],1.9,M.cabler); cable(R,[(-18,-5,17),(-30,-5,15),(-40,-4,8),(-46,-3,-3)],1.9,M.cable); xt(R,(-48,0,-9),1.); cable(R,[(-12,0,28.6),(-17,0,29.4),(-22,0,33.6),(-26,0,38)],.9,M.cable); antena(R,(-26,0,38),(-.80,0,.6),30); return 8+H+3.6,(a,a),dict(Z=8,h=H)
# ---------------------------------------------------------------- Tiny Trainer de 3" (Five33, placa en X ancha de una pieza)
def tt():
    R=bl.empty('TT'); ax,ay=45.,54.; mm=[(sx*ax,sy*ay) for sx in(1,-1) for sy in(1,-1)]; g=[box(-31,-19,19.4,19).buffer(-6).buffer(6),Polygon([(21.4,-8.5),(21.4,8.5),(17,14),(-34,12),(-34,-12),(17,-14)])]
    for x,y in mm:
        an=math.atan2(y,x); g+=[LineString([(x*.12,y*.12),(x,y)]).buffer(6.2),translate(rotate(hexag(11.6),math.degrees(an),origin=(0,0)),x,y)]
    g=suave(unary_union(g),3.); h=[]
    for x,y in mm:
        h.append(Point(x,y).buffer(3.1)); an=math.atan2(y,x)
        for k in range(4): b=an+math.pi/4+k*math.pi/2; h.append(LineString([(x+4.4*math.cos(b),y+4.4*math.sin(b)),(x+6.1*math.cos(b),y+6.1*math.sin(b))]).buffer(1.15))
        h.append(LineString([(x*.50,y*.50),(x*.66,y*.66)]).buffer(1.7))
    d=25.5/math.sqrt(2); so=[(17.9,9.3),(17.9,-9.3),(-28,8),(-28,-8)]; c=[q for q in agujeros('tt_racer52',1,stl('tt_racer52')[0][:,1].max()) if .8<q[1]<1.8]
    h+=[Point(p).buffer(1.15) for p in((d,0),(-d,0),(0,d),(0,-d),(8,8),(8,-8),(-8,8),(-8,-8))]+[Point(0,0).buffer(3.4)]+[box(-12,s*10.5-1.3,10,s*10.5+1.3).buffer(.4) for s in(1,-1)]+[box(-25,-3.4,-21.5,3.4).buffer(.8)]
    # columnas del canopy: agujeros del Racer52 de Five33 (X = -z, Y = -x)
    V0,_=stl('tt_racer52'); cx=(V0[:,0].min()+V0[:,0].max())/2; col=[(-q[0][1],-(q[0][0]-cx)) for q in c]; print('  columnas TT:',np.round(col,1).tolist())
    if len(col)>=2: so=col[:2]+so[2:]
    h+=[Point(p).buffer(1.1) for p in so]; curva('placa',g.difference(unary_union(h)),3,M.cf,R,-3,.2)
    # pod tipo Racer52 a 53°: del sistema de impresión al del dron
    t=math.radians(53); AX=np.array([math.cos(t),0,math.sin(t)]); NV=np.array([-math.sin(t),0,math.cos(t)]); C0=np.array([34.5,0,10.5]); V,F=stl('tt_pod',7000); L=[q for q in agujeros('tt_pod',2,0.) if 6<q[1]<7.5]; xc=L[0][0]; print('  túnel del pod TT:',xc.round(2),round(L[0][1],2))
    W=(V[:,:1]-xc[0])*NV+(V[:,1:2]-xc[1])*np.array([0,1.,0])+(9.65-V[:,2:3])*AX+np.array([0,0,0])+NV*(NV@C0)+AX*(AX@C0); W[:,2]-=2; malla('pod',W,F,M.tpu,R,32); camara(R,C0+AX*9.7-[0,0,2],53)
    for x,y in so: torno('sep',[(1.,0),(1.75,0),(1.75,16),(1.,16)],M.sep,R).location=(x*S,y*S,0)
    tornillos(R,so[2:],18.2+3,1.9,1.2); tornillos(R,so,-3,1.9,1.2,-1)
    V,F=stl('tt_aleta',6000); print('  aleta TT: agujeros',[(q[0].round(1).tolist(),round(q[1],2)) for q in agujeros('tt_aleta',2,V[:,2].min()) if .8<q[1]<2]); q=[q for q in agujeros('tt_aleta',2,V[:,2].min()) if .8<q[1]<2]; y0=np.mean([k[0][1] for k in q]) if q else -28; W=np.c_[-28-(V[:,1]-y0),V[:,0],V[:,2]+16.1]; malla('aleta',W,F,M.tpu,R,30)
    for y in(1,-1): caja('correa',(-1,y*15.9,-3.4),(15,1.1,8),M.correa,R,.3); caja('correa',(-1,y*13.2,.6),(15,6.4,1.1),M.correa,R,.3)
    goma(R,0,3.0,45); placa_el(R,3.0,33,45,7); goma(R,4.3,4.6,45); placa_el(R,9.4,31,45,8,False)
    for x,y in mm: motor14(R,x,y,0,M.camp,M.rosa,ang=math.atan2(y,x)); tornillos(R,[(x+5.2*math.cos(math.atan2(y,x)+math.pi/4+k*math.pi/2),y+5.2*math.sin(math.atan2(y,x)+math.pi/4+k*math.pi/2)) for k in range(4)],-3,1.9,1.2,-1)
    cables_motor(R,ax,ay,0,22,63,1.25,.5,1.2); bateria(R,(-9,0,-5.6-8.5),(62,30,17)); cable(R,[(-16,4,4),(-28,5,2),(-40,3,-4)],1.3,M.cabler); cable(R,[(-16,-1,4),(-28,-1,2),(-40,0,-4)],1.3,M.cable); xt(R,(-46,1,-8),.62); torno('cond',[(.01,0),(4.,0),(4.1,.3),(4.1,11.6),(3.9,12),(.01,12)],M.cond,R).matrix_local=Matrix.Translation((-24*S,16*S,5*S))@Matrix.Rotation(math.pi/2,4,'X')
    for x,y in mm:                                                            # tiras de LED bajo los brazos
        an=math.atan2(y,x); e=bl.empty('led',R); e.location=(x*.55*S,y*.55*S,-3.6*S); e.rotation_euler=(0,0,an); _c('t',(0,0,0),(20,8,.5),M.pcb,e,0); [_c('l',(k*8,0,-.9),(5,5,1.4),M.etiq,e,0) for k in(-1,0,1)]
    antena(R,(-30-20,0,46),(-.5,0,.86),18,True); return 13.1+2.2,(ax,ay),dict(Z=0,h=9.7)
# ---------------------------------------------------------------- Tiny Trainer HD de 3,5" (Five33): brazos sueltos, canopy inyectado y TPU de sus STL
def tthd():
    R=bl.empty('TTHD'); ax,ay=57.5,64.12; mm=[(sx*ax,sy*ay) for sx in(1,-1) for sy in(1,-1)]
    for x,y in mm:
        an=math.atan2(y,x); l=math.hypot(ax,ay); b=unary_union([Polygon([(9,-7),(l-10,-5.4),(l-10,5.4),(9,7)]),translate(hexag(11.4),l,0)]); b=suave(b,3.); b=b.difference(Point(l,0).buffer(3.2)).difference(LineString([(34,0),(52,0)]).buffer(1.8))
        for k in range(4): q=math.pi/4+k*math.pi/2; b=b.difference(LineString([(l+5.5*math.cos(q),5.5*math.sin(q)),(l+6.4*math.cos(q),6.4*math.sin(q))]).buffer(1.15))
        curva('brazo',rotate(b,math.degrees(an),origin=(0,0)),4,M.cf,R,-4,.25)
    g=suave(unary_union([box(-44,-15,44,15),box(-26,-20,26,20)]),4.); h=unary_union([Point(0,0).buffer(6)]+[Point(x,y).buffer(1.2) for x in(38,-38) for y in(12,-12)]+[box(-32,-6,-14,6).buffer(1.5),box(14,-6,32,6).buffer(1.5)]); curva('abajo',g.difference(h),2,M.cf,R,-6,.18); curva('arriba',g.difference(h),1.5,M.cf,R,0,.18)
    V,F=stl('tthd_brazo')
    for sx in(1,-1):                                                          # protector de Five33: x lateral, y alto, -z delante; motor en (64,12 · 57,50)
        for sy in(1,-1): W=np.c_[-V[:,2]*sx,V[:,0]*sy,V[:,1]-V[:,1].min()-7.]; malla('protector',W,F if sx*sy>0 else F[:,::-1],M.tpua,R,32)
    V,F=stl('tthd_funda'); F=F[(V[F][:,:,0].max(1)<17.5)&(V[F][:,:,0].min(1)>-21.9)]; W=np.c_[-V[:,2],-V[:,0],V[:,1]+.9]; malla('funda',W,F,M.tpua,R,30)
    V,F=stl('tthd_antena',4000); W=np.c_[-V[:,2],-V[:,0],V[:,1]-V[:,1].min()+1.6]; malla('antena',W,F,M.tpua,R,32)
    # canopy inyectado: huso con la nariz cortada por la cámara
    nu,nv=30,28; V=[];Fc=[]; X0,X1=-46.,50.
    for i in range(nu+1):
        u=i/nu; x=X0+(X1-X0)*u; w=19.5*(1-abs(2*u-1.05)**3.2*.42)*min(1,(u*9+.35))**.5; hh=(8+21*math.sin(min(1,u*1.18+.05)*math.pi*.62)**1.3)*min(1,(u*7+.3))**.6
        for j in range(nv+1): f=math.pi*j/nv; e=.62; V.append((x+(3.5*math.sin(f) if u>.9 else 0),w*np.sign(math.cos(f))*abs(math.cos(f))**e,1.6+hh*abs(math.sin(f))**e))
    for i in range(nu):
        for j in range(nv): q=i*(nv+1)+j; Fc+=[(q,q+1,q+nv+2,q+nv+1)]
    n0=nu*(nv+1); V.append((X1-2,0,12.)); Fc+=[(n0+j,n0+j+1,len(V)-1) for j in range(nv)]; malla('casco',V,Fc,M.casco,R,40)
    torno('visera',[(7.2,-6),(8.4,-5),(8.4,2.2),(7.8,2.8),(7.2,2.6)],M.tpua,R).matrix_local=Matrix.Translation((49*S,0,14.5*S))@Matrix.Rotation(math.radians(50),4,'Y'); camara(R,(50.5,0,15.8),40)
    for x,y in mm: motor14(R,x,y,0,M.teal,M.rosa,'1804',ang=math.atan2(y,x)); tornillos(R,[(x+6*math.cos(math.atan2(y,x)+math.pi/4+k*math.pi/2),y+6*math.sin(math.atan2(y,x)+math.pi/4+k*math.pi/2)) for k in range(4)],-4,1.9,1.2,-1)
    cables_motor(R,ax,ay,0,24,74,1.4,.55,1.2); bateria(R,(3,0,-8.4-8.),(66,20.5,15.6),strap=False); cable(R,[(-20,4,4),(-40,5,3),(-52,3.4,-3),(-55,2.4,-8)],1.3,M.cabler); cable(R,[(-20,-1,4),(-40,-1,3),(-52,-.6,-3),(-55,-.2,-8)],1.3,M.cable); xt(R,(-57,1,-9),.62); antena(R,(-47,0,10),(-.72,0,.69),30); return 13.2+2.2,(ax,ay),dict(Z=0,h=9.8)
# ---------------------------------------------------------------- palas: cuerda, torsión y barrido; giro contrario a las agujas (la otra es su espejo)
PALAS=dict(yuki5129=(129.7,2.9,[(6,7.5),(10,10.5),(20,13.6),(32,13.4),(45,11.6),(55,9.4),(61,6.8),(64.2,3.2)],7.,(.46,.50,.55),6.6),mck51466=(131.8,3.6,[(6,8),(10,11.2),(20,14.4),(32,14.2),(45,12.2),(55,9.6),(62,6.4),(65.3,2.8)],7.,(.60,.80,.02),6.6),
  gf3020=(76.5,2.0,[(4,5.4),(8,7.8),(15,9.5),(21,9.2),(28,7.6),(33,5.8),(36.5,3.8),(37.9,1.8)],4.6,(.42,.46,.50),4.2),hq333=(76.2,3.0,[(4,6),(8,8.8),(15,10.9),(21,10.6),(28,8.8),(33,6.6),(36.4,4.2),(37.8,2)],4.6,(.62,.64,.66),4.2),gf3052=(76.2,5.2,[(4,6),(8,8.6),(15,10.6),(21,10.4),(28,8.8),(33,6.8),(36.4,4.4),(37.8,2)],4.6,(.10,.36,.66),4.2),
  hq35253=(88.9,2.5,[(4,6.4),(9,9.6),(17,12),(24,11.8),(32,9.8),(38,7.4),(42.5,4.6),(44.2,2.2)],4.8,(.62,.64,.66),4.4),gf3525=(88.9,2.5,[(4,6),(9,8.8),(17,10.9),(24,10.6),(32,8.8),(38,6.6),(42.5,4.2),(44.2,2)],4.8,(.42,.46,.50),4.4),hq35353=(88.9,3.5,[(4,6.4),(9,9.4),(17,11.8),(24,11.6),(32,9.7),(38,7.3),(42.5,4.6),(44.2,2.2)],4.8,(.62,.64,.66),4.4))
def pala(k):
    D,P,C,rb,col,hb=PALAS[k]; R=bl.empty(k); m=bpy.data.materials.new('pala_'+k); MT['pala_'+k]=(37,col); Rr=D/2; C=np.array(C); rs=np.concatenate([[rb-.8],np.linspace(rb+.5,Rr*.86,13),Rr*np.array([.90,.935,.965,.985,.996])]); nc=9; x=(1-np.cos(np.linspace(0,np.pi,nc)))/2; big=D>100
    torno('buje',[(2.6 if big else .8,-hb*.42),(rb-.4,-hb*.42),(rb,-hb*.36),(rb,hb*.40),(rb-.5,hb*.5),(2.6 if big else .8,hb*.5)],m,R)
    for b in range(3):
        V=[];F=[]
        for r in rs:
            c=np.interp(r,C[:,0],C[:,1]); u=r/Rr; th=np.interp(u,[.1,.25,.6,1],[1.7,1.15,.8,.40]) if big else np.interp(u,[.1,.25,.6,1],[1.2,.85,.6,.32]); be=math.atan(P*25.4/(2*math.pi*max(r,6)))*.94; sw=np.interp(u,[.1,.35,.65,.86,1],[0,-.6,.0,1.6,4.6])*Rr/65; yt=2.6*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4)*2; cam=.055*4*x*(1-x)*c
            for s,xs in((1,range(nc)),(-1,range(nc-2,0,-1))):
                for q in xs: X=(.36-x[q])*c; Z=cam[q]+s*yt[q]*th/2; V.append((r,X*math.cos(be)-Z*math.sin(be)-sw,X*math.sin(be)+Z*math.cos(be)))
        n=2*nc-2; F=[(i*n+q,i*n+(q+1)%n,(i+1)*n+(q+1)%n,(i+1)*n+q) for i in range(len(rs)-1) for q in range(n)]+[tuple(range((len(rs)-1)*n,len(rs)*n))]; o=malla('p',V,F,m,R,50); o.rotation_euler=(0,0,2*math.pi*b/3)
    if not big: [bl.tornillo('t',sx*2.5,0,hb*.5,M.negro,R,1.5,.9) for sx in(-1,1)]
# ---------------------------------------------------------------- de Blender a la aplicación
CUENTA={}
def junta(raiz,cdg=(0,0,0)):
    """vértices (m), normales, tangentes, uv, material y tinte de todo lo que cuelga de raiz"""
    dg=bpy.context.evaluated_depsgraph_get(); T=[];N=[];U=[];G=[];K=[];C=[]
    for o in raiz.children_recursive:
        if o.type not in('MESH','CURVE'): continue
        ev=o.evaluated_get(dg); me=ev.to_mesh(); 
        if me is None or not len(me.polygons): continue
        me.calc_loop_triangles(); W=np.array(ev.matrix_world); nt=len(me.loop_triangles); li=np.empty(nt*3,int); me.loop_triangles.foreach_get('loops',li); vi=np.empty(nt*3,int); me.loop_triangles.foreach_get('vertices',vi); co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        nr=np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector',nr); nr=nr.reshape(-1,3)[li]; CUENTA[o.name.split('.')[0]]=CUENTA.get(o.name.split('.')[0],0)+nt; p=co[vi]; w=(p@W[:3,:3].T+W[:3,3])/S-np.array(cdg); IT=np.linalg.inv(W[:3,:3]); nw=nr@IT; nw/=np.linalg.norm(nw,axis=1)[:,None]+1e-12; flip=np.linalg.det(W[:3,:3])<0
        uv=p[:,:2]/S if o.type=='MESH' else np.zeros((len(p),2)); tg=np.tile(W[:3,0]/np.linalg.norm(W[:3,0]),(len(p),1)); k=(me.materials[0].name if me.materials else 'plas').split('.')[0]; q=np.arange(len(p)).reshape(-1,3); q=q[:,::-1] if flip else q; q=q.ravel()
        T.append(w[q]);N.append(nw[q]);U.append(uv[q]);G.append(tg[q]);can=(np.abs(nr[q][:,2])<.7) if k=='cf' else np.zeros(len(q),bool); K.append(np.where(can,30,MT[k][0]));C.append(np.where(can[:,None],np.array([.019,.019,.021]),np.array(MT[k][1]))); ev.to_mesh_clear()
    return [np.concatenate(a) for a in(T,N,U,G,K,C)]
def oclusion(P,N,rayos=40,alc=26.):
    """cuánto cielo ve cada vértice (0-1), con rayos hasta alc mm; se calcula por vértice distinto"""
    if os.environ.get('CUENTA'): return np.ones(len(P)),len(P)
    t=BVHTree.FromPolygons([tuple(v) for v in P],[tuple(f) for f in np.arange(len(P)).reshape(-1,3)],epsilon=0.); u,i=np.unique(np.round(np.c_[P*10,N*6]),axis=0,return_inverse=True); f=np.zeros(len(u),int); f[i]=np.arange(len(P)); r=np.random.default_rng(2); a=(np.arange(rayos)+.5)/rayos; ph=np.arange(rayos)*2.39996; D0=np.c_[np.sqrt(a)*np.cos(ph),np.sqrt(a)*np.sin(ph),np.sqrt(1-a)]; o=np.empty(len(u))
    for k,j in enumerate(f):
        n=N[j]; e=np.array([1.,0,0]) if abs(n[0])<.8 else np.array([0,1.,0]); x=np.cross(n,e); x/=np.linalg.norm(x)+1e-9; y=np.cross(n,x); D=D0@np.array([x,y,n]); p=Vector(P[j]+n*.12); s=0.
        for d in D:
            h=t.ray_cast(p,Vector(d),alc)
            if h[0] is not None: s+=1-(h[3]/alc)**1.5
        o[k]=1-s/rayos
    return o[i],len(u)
def empaqueta(L):
    P,N,U,G,K,C,O=L; q=np.c_[np.round(P*200),np.round(N*127),np.round(U*100),np.round(G*127),K,np.round(np.sqrt(np.clip(C,0,1))*255),np.round(np.clip(O,0,1)*255)].astype(np.int32); u,i=np.unique(q,axis=0,return_inverse=True); n=len(u); b=np.zeros(n,dtype=np.dtype([('p','<i2',3),('u','<i2',2),('n','i1',3),('k','u1'),('g','i1',3),('o','u1'),('c','u1',3),('x','u1')])); b['p']=u[:,:3]; b['n']=u[:,3:6]; b['u']=np.clip(u[:,6:8],-32767,32767); b['g']=u[:,8:11]; b['k']=u[:,11]; b['c']=u[:,12:15]; b['o']=u[:,15]; return b.tobytes(),i.astype('<u4').tobytes(),n,len(i)
CDG=dict(FOX=(-1.4,0,6.0),STB5=(0,0,.3),TT=(-.4,0,-.4),TTHD=(0,0,.5))
if __name__=='__main__':
    sel=[a for a in sys.argv[1:] if a in CDG] or ([] if 'PALAS' in sys.argv else list(CDG)); t0=time.time(); H=[];B=[];off=0
    for k in sel+(['palas'] if len(sel)==4 or 'PALAS' in sys.argv else []):
        bl.reset(); materiales()
        if k=='palas': J=[(p,pala(p)) for p in PALAS]; info={}
        elif k in CDG: zp,arm,mt=dict(FOX=fox,STB5=stb5,TT=tt,TTHD=tthd)[k](); J=[(k,None)]; info=dict(plano=round(zp-CDG[k][2],2),motor=[round(v,2) for v in arm])
        bpy.context.view_layer.update()
        for n,_ in J:
            L=junta(bpy.data.objects[n],CDG.get(n,(0,0,0))); O,nu=oclusion(L[0],L[1],24 if k=='palas' else 40); vb,ib,nv,ni=empaqueta([*L,O]); H.append(dict(id=n,v=off,nv=nv,i=off+len(vb),ni=ni,caja=[L[0].min(0).round(1).tolist(),L[0].max(0).round(1).tolist()],**info)); B+=[vb,ib]; off+=len(vb)+len(ib); print(f'{n}: {ni//3} triángulos, {nv} vértices, {(len(vb)+len(ib))/1e6:.2f} MB, caja {H[-1]["caja"]} {info} {time.time()-t0:.0f} s',flush=True)
    if os.environ.get('CUENTA'): print(sorted(CUENTA.items(),key=lambda a:-a[1])[:26])
    d=os.environ.get('SAL',RAIZ+'/assets'); open(d+'/drones.bin','wb').write(b''.join(B)); json.dump(H,open(d+'/drones.json','w'))
