"""Genera las especies de Pirque: tronco y ramas en malla + racimos de hojas en tarjetas, con tres niveles de detalle.
Vértice de 24 bytes: pos f32x3 · normal i8x3 + oclusión u8 · uv u16x2 · (viento, capa, variación, tipo) u8x4"""
import numpy as np, json, math, sys
OUT='/home/claude/sim/assets/'
CELLS=['euca0','euca1','schi0','popl0','popl1','broa0','broa1','ever0','oliv0','pino0','abet0','cipr0','shru0','shru1','shru2','boug0','hier0','hier1','rama0','rama1','quin0','mato0','cipr1','cipm0','pinc0','pinp0','zarz0']  # capas 0..26 del atlas de hojas (512x512)
PALMS=['palm0','palm1','seca0','vara0','vara1']                                                                                                                        # capas del atlas alargado 1536x512
CI={n:i for i,n in enumerate(CELLS)}; PI_={n:i for i,n in enumerate(PALMS)}
def nz(v): v=np.asarray(v,float); return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
class Tree:
    def __init__(s,seed): s.r=np.random.default_rng(seed); s.br=[]; s.cl=[]      # ramas: (puntos, radios, nivel); racimos: (pos, dir, normal, tamaño, celda, tipo)
    def branch(s,p,d,L,r0,r1,n,lvl,droop=0,wig=.08,up=0,curv=None):
        P=[np.array(p,float)]; d=nz(d)
        for i in range(n): d=nz(d+np.array([0,0,(up-droop)/n])+s.r.normal(0,wig,3)+(0 if curv is None else np.array(curv)/n)); P.append(P[-1]+d*L/n)
        P=np.array(P); s.br.append((P,np.linspace(r0,r1,n+1)**1.0,lvl)); return P
    def pon(s,p,d,n,size,cell,kind=0,asp=1.0,rect=(0,1,0,1),eje=None): s.cl.append((np.asarray(p,float),np.asarray(d,float),np.asarray(n,float),size,cell,kind,asp,rect,eje))   # rect: trozo de la celda; eje: (punto,dirección) de la rama a la que pertenece
    def curva(s,p,d,L,r0,r1,n,lvl,z0=0.,z1=0.,wig=.03):
        """rama con curvatura propia: z0 al principio y z1 al final (positivo = levanta)"""
        P=[np.array(p,float)]; d=nz(d)
        for i in range(n): k=(i+.5)/n; d=nz(d+np.array([0,0,(z0*(1-k)+z1*k*k*1.8)/n])+s.r.normal(0,wig,3)); P.append(P[-1]+d*L/n)
        P=np.array(P); s.br.append((P,np.linspace(r0,r1,n+1),lvl)); return P
    def at(s,P,u): i=min(u*(len(P)-1),len(P)-1.001); k=int(i); return P[k]+(P[k+1]-P[k])*(i-k), nz(P[k+1]-P[k])
    def leafs(s,P,n,size,cell,u0=.3,ang=50,spread=1.0,droop=0.0,kind=0,center=None,jit=.12):
        for j in range(n):
            u=u0+(1-u0)*((j+s.r.random())/n); q,t=s.at(P,u); a=s.r.normal(0,1,3); a=nz(a-t*(a@t)); an=math.radians(ang)*(1-.45*u)*(1+s.r.normal(0,.2)); d=nz(t*math.cos(an)+a*math.sin(an)*spread+np.array([0,0,-droop])); nn=nz(np.cross(d,s.r.normal(0,1,3))); 
            s.cl.append((q+s.r.normal(0,jit*size,3),d,nn,size*(1+s.r.normal(0,.15)),cell if isinstance(cell,int) else int(s.r.choice(cell)),kind))
def rotv(t,ang,az):
    a=nz(np.cross(t,[0,0,1.0]) if abs(t[2])<.95 else np.array([1.0,0,0])); b=np.cross(t,a); return nz(t*math.cos(ang)+(a*math.cos(az)+b*math.sin(az))*math.sin(ang))
def broadleaf(seed,H=12,R=4.5,trunk=2.2,cells=('broa0','broa1'),size=.95,n1=9,n2=8,n3=5,nl=5,ang1=52,droop=.15,r0=None,lean=.04,dome=1.0,ldroop=.1,top=.35):
    t=Tree(seed); r=t.r; r0=r0 or H*.022; cs=[CI[c] for c in cells]
    P=t.branch([0,0,-.15],[r.normal(0,lean),r.normal(0,lean),1],H*.80,r0,r0*.25,14,0,wig=.035)
    for i in range(n1):
        u=(trunk+ (H*.80-trunk)*((i+r.random()*.5)/n1)**.9)/(H*.80); q,tt=t.at(P,min(u,.98)); az=i*2.399+r.normal(0,.3); a=math.radians(ang1*(1.15-.55*u)); prof=np.sqrt(max(0.02,1-((u-.42)/.72)**2)); L=R*prof*(1+r.normal(0,.12))*dome
        B=t.branch(q,rotv(tt,a,az),max(L,.7),r0*.42*(1-.5*u),r0*.08,9,1,droop=droop,wig=.06,up=.35)
        for j in range(n2):
            v=.25+.75*(j+r.random()*.6)/n2; q2,t2=t.at(B,min(v,.99)); L2=max(L*.50*(1.15-.7*v),.5)*(1+r.normal(0,.15)); C=t.branch(q2,rotv(t2,math.radians(48*(1+r.normal(0,.25))),r.random()*6.28),L2,r0*.10*(1-.4*v),r0*.03,6,2,droop=droop,wig=.09,up=.25)
            t.leafs(C,nl,size,cs,.25,55,droop=ldroop)
            for k in range(n3): w=.3+.7*r.random(); q3,t3=t.at(C,w); D=t.branch(q3,rotv(t3,math.radians(50),r.random()*6.28),L2*.5,r0*.03,r0*.015,4,3,droop=droop,wig=.1); t.leafs(D,max(1,nl//2),size,cs,.3,60,droop=ldroop)
    t.H=H; t.R=R; return t
def eucalyptus(seed,H=22,R=4.8):
    t=Tree(seed); r=t.r; cs=[CI['euca0'],CI['euca1']]; r0=.34
    P=t.branch([0,0,-.2],[r.normal(0,.05),r.normal(0,.05),1],H*.93,r0,.03,22,0,wig=.035)
    for i in range(30):
        u=.14+.84*(i/30)**.95; q,tt=t.at(P,u); az=i*2.399+r.normal(0,.4); prof=(1.05-u)**.55*min(1,(u+.12)/.35); L=R*prof*(1+r.normal(0,.22)); B=t.branch(q,rotv(tt,math.radians(46*(1+r.normal(0,.2))),az),max(L,.9),.12*(1.1-u),.015,9,1,droop=.55,wig=.08,up=.35)
        for j in range(8): v=.2+.8*(j+r.random())/8; q2,t2=t.at(B,min(v,.99)); C=t.branch(q2,rotv(t2,math.radians(50),r.random()*6.28),max(.45,L*.38*(1.2-v)),.02,.006,6,2,droop=1.1,wig=.1); t.leafs(C,6,1.15,cs,.2,40,droop=.9)
    t.H=H; t.R=R; return t
def schinus(seed,H=14.5,R=5.0):
    """pimiento: tronco grueso y corto, brazos que se abren y copa redonda, tupida, con las ramillas colgando"""
    t=Tree(seed); r=t.r; c=CI['schi0']; P=t.branch([0,0,-.2],[r.normal(0,.08),r.normal(0,.08),1],H*.23,.52,.40,7,0,wig=.06); top=P[-1]
    def cuelga(q,s,dz=.35): a=r.random()*6.28; t.pon(q+np.array([0,0,-dz*s]),np.array([r.normal(0,.12),r.normal(0,.12),-1.0]),[math.cos(a),math.sin(a),.05],s,c,1,1.0)
    for i in range(7):
        az=i*2.399+r.normal(0,.25); an=math.radians(16+44*math.sqrt((i+.3)/7)); L=H*.70*(1-.22*math.sin(an)); B=t.curva(top+np.array([0,0,-.15*i/7]),np.array([math.sin(an)*math.cos(az),math.sin(an)*math.sin(az),math.cos(an)]),L,.20*(1-.35*i/7),.03,11,1,.10,-.35,.06)
        for j in range(13):
            v=.20+.78*(j+r.random()*.6)/13; q,tt=t.at(B,v); L2=R*.52*(1.15-.75*v)*(1+r.normal(0,.18)); C=t.curva(q,nz(rotv(tt,math.radians(52+r.normal(0,8)),r.random()*6.28)+[0,0,.10]),max(.6,L2),.045*(1.2-v),.010,8,2,.05,-.95,.06)
            for k in range(8):
                w=.18+.80*(k+r.random()*.7)/8; q2,_=t.at(C,min(w,.985)); cuelga(q2,(1.05+.45*r.random())*(1.0 if q2[2]>3.2 else .75))
            for k in range(3): w=.35+.6*r.random(); q2,t2=t.at(C,w); D=t.curva(q2,nz(rotv(t2,math.radians(55),r.random()*6.28)+[0,0,-.1]),L2*.42,.012,.005,4,3,0,-1.1,.08); [cuelga(t.at(D,x)[0],1.0+.4*r.random()) for x in(.45,.92)]
    k=R/np.percentile([math.hypot(c[0][0],c[0][1]) for c in t.cl],97); e=np.array([k,k,1.]); t.br=[(P*e if l else P,q,l) for P,q,l in t.br]; t.cl=[(c[0]*e,*c[1:]) for c in t.cl]      # al ancho pedido
    t.H=H; t.R=R; t.fino=1; return t
def poplar(seed,H=16,R=1.9):
    t=Tree(seed); r=t.r; cs=[CI['popl0'],CI['popl1']]; r0=.16
    P=t.branch([0,0,-.15],[r.normal(0,.03),r.normal(0,.03),1],H*.97,r0,.012,20,0,wig=.02)
    for i in range(46):
        u=.10+.88*(i/46); q,tt=t.at(P,u); az=i*2.399+r.normal(0,.4); L=R*1.7*(1.08-u)**.6*min(1,(u+.08)/.3)*(1+r.normal(0,.18)); B=t.branch(q,rotv(tt,math.radians(30*(1+r.normal(0,.2))),az),max(L,.5),.05*(1.1-u),.006,8,1,droop=0,wig=.05,up=.45)
        t.leafs(B,7,.95,cs,.12,42)
    t.H=H; t.R=R; return t
def conifer(seed,H=17,R=3.6,cell='abet0',size=1.25,n=70,base=.10,droop=.35,ang=78,up=.15,open_=0.,nl=7):
    t=Tree(seed); r=t.r; c=CI[cell]; r0=H*.015
    P=t.branch([0,0,-.15],[r.normal(0,.02),r.normal(0,.02),1],H,r0,.01,20,0,wig=.012)
    for i in range(n):
        u=base+(.985-base)*(i/n)**.95; q,tt=t.at(P,u); az=i*2.399+r.normal(0,.35); L=R*(1.03-u)**.85*(1+r.normal(0,.20+open_))*min(1,(u-base+.10)/.18); 
        if L<.15: L=.15
        B=t.branch(q,rotv(tt,math.radians(ang*(1.05-.35*u)),az),L,.035*(1.2-u)+.008,.004,7,1,droop=droop,wig=.04,up=up); m=max(2,int(nl*L/R*1.6))
        for j in range(m):
            v=(j+.6)/m; q2,t2=t.at(B,min(v,.98)); s2=1 if j%2 else -1; side=nz(np.cross(t2,[0,0,1])); d=nz(t2*.8+side*s2*.55*(1-v)+np.array([0,0,r.normal(0,.12)])); nn=nz(np.array([0,0,1.])+r.normal(0,.28,3)); t.cl.append((q2,d,nn,size*(1.05-.45*u)*(1+r.normal(0,.12)),c,2))
    t.H=H; t.R=R; return t
def cypress(seed,H=13,R=1.7,flare=1.0):
    t=Tree(seed); r=t.r; c=CI['cipr0']; r0=.15
    P=t.branch([0,0,-.15],[r.normal(0,.02),r.normal(0,.02),1],H,r0,.01,16,0,wig=.015)
    for i in range(95):
        u=.04+.95*(i/95); q,tt=t.at(P,u); az=i*2.399+r.normal(0,.5); L=R*1.35*(1.03-u)**.75*min(1,(u+.05)/.16)*(1+r.normal(0,.16)); B=t.branch(q,rotv(tt,math.radians(48*flare*(1+r.normal(0,.15))),az),max(L,.25),.03*(1.1-u)+.006,.004,5,1,droop=0,wig=.05,up=.55); t.leafs(B,4,1.05,c,.35,28)
    t.H=H; t.R=R; return t
def macrocarpa(seed,H=14,R=4.2,n=92,ang=60):
    """ciprés grande y abierto, con plumas ascendentes y follaje hasta el suelo"""
    t=Tree(seed); r=t.r; c=CI['cipr1']; r0=H*.018
    P=t.branch([0,0,-.15],[r.normal(0,.03),r.normal(0,.03),1],H*.97,r0,.015,18,0,wig=.02)
    for i in range(n):
        u=.03+.95*(i/n)**.92; q,tt=t.at(P,u); az=i*2.399+r.normal(0,.45); L=R*1.22*(1.03-u)**.66*min(1,(u+.12)/.24)*(1+r.normal(0,.20)); L=max(L,.45); B=t.branch(q,rotv(tt,math.radians(ang*(1.12-.55*u)*(1+r.normal(0,.10))),az),L,.050*(1.12-u)+.008,.006,8,1,droop=.05,wig=.05,up=.62); m=int(4+L*3.4)
        for j in range(m):
            v=.14+.84*(j+r.random()*.8)/m; q2,t2=t.at(B,min(v,.985)); d=nz(rotv(t2,math.radians(20+22*r.random()),r.random()*6.28)+np.array([0,0,.16])); nn=nz(np.cross(d,r.normal(0,1,3))); t.cl.append((q2,d,nn,1.18*(1.12-.32*v)*(1+r.normal(0,.13))*(.72+.28*min(1,L/2)),c,0))
        q2,t2=t.at(B,.93); t.cl.append((q2,t2,nz(np.cross(t2,r.normal(0,1,3))),1.10,c,0))
    t.H=H; t.R=R; return t
def conifera_densa(seed,H=16,R=4.3):
    """la conífera grande del fondo: cónica irregular, muy tupida, ramas que caen y levantan la punta"""
    t=conifer(seed,H,R,'abet0',1.42,150,.035,.55,86,.42,.10,9); r=t.r; c=CI['pino0']
    for P,rad,l in list(t.br):
        if l==1:
            L=np.linalg.norm(P[-1]-P[0])
            for v in ((.45,.62,.8,.95) if L>1.6 else (.6,.92)): q,t2=t.at(P,v); d=nz(t2+r.normal(0,.35,3)+np.array([0,0,.18])); t.cl.append((q,d,nz(np.cross(d,r.normal(0,1,3))),.85*(1+r.normal(0,.15)),c,0))
    return t
def pine(seed,H=16,R=3.8):
    t=Tree(seed); r=t.r; c=CI['pino0']; r0=.24
    P=t.branch([0,0,-.15],[r.normal(0,.03),r.normal(0,.03),1],H,r0,.02,18,0,wig=.025)
    for i in range(40):
        u=.22+.77*(i/40); q,tt=t.at(P,u); az=i*2.399+r.normal(0,.4); L=R*(1.05-u)**.65*(1+r.normal(0,.25)); B=t.branch(q,rotv(tt,math.radians(72*(1.1-.4*u)),az),max(L,.5),.07*(1.15-u)+.01,.012,8,1,droop=.1,wig=.07,up=.45)
        for j in range(5): v=.35+.65*(j+r.random())/5; q2,t2=t.at(B,min(v,.98)); C=t.branch(q2,rotv(t2,math.radians(45),r.random()*6.28),max(.4,L*.30),.018,.008,4,2,wig=.08,up=.5); t.leafs(C,4,.95,c,.3,45)
    t.H=H; t.R=R; return t
MITAD=((.03,.47,0,1),(.53,.97,0,1)); CUARTO=((0,.5,0,.5),(.5,1,0,.5),(0,.5,.5,1),(.5,1,.5,1))
def perp(d,r,cerca=None):
    """normal de una tarjeta: perpendicular a d, al azar o lo más parecida a la dirección pedida"""
    v=r.normal(0,1,3) if cerca is None else np.asarray(cerca,float)+r.normal(0,.25,3); return nz(v-d*(v@d))
def cipres(seed,H=17,R=3.3,n=96,abre=0.):
    """ciprés de Monterrey joven: espigas ascendentes que sobresalen y guía larga, tupido hasta el suelo"""
    t=Tree(seed); r=t.r; c=CI['cipm0']; P=t.branch([0,0,-.15],[r.normal(0,.012),r.normal(0,.012),1],H*.97,H*.0145,.012,22,0,wig=.010)
    q,tt=t.at(P,1-2.5/H); a0=r.random()*3.14
    for k in range(3): a=a0+k*1.047; t.pon(q+tt*(.06*k),tt,[math.cos(a),math.sin(a),0],2.75,c,0,.36,MITAD[k%2],(q,tt))
    for i in range(n):
        u=.015+.90*(i/n)**.88; q,tt=t.at(P,u); az=i*2.399+r.normal(0,.35); f=min(1,.55+u*3.2); L=R*1.42*(1.02-u)**.74*f*(1+r.normal(0,.13)); L*=1.28 if r.random()<.14 else 1.0; L=max(L,.8); an=math.radians((64+abre)-27*u+r.normal(0,5)); B=t.curva(q,rotv(tt,an,az),L,.045*(1.12-u)+.008,.005,8,1,.10,.42,.028); fino=min(1,L/2.4)
        Lt=min(L*.72,2.3); q1,t1=t.at(B,1-.86*Lt/L); n1=perp(t1,r,[0,0,1]); rc=MITAD[i%2]; t.pon(q1,t1,n1,Lt,c,0,.42,rc,(q1,t1)); t.pon(q1,t1,nz(np.cross(t1,n1)),Lt*.96,c,0,.40,MITAD[(i+1)%2],(q1,t1))
        m=max(3,int(L*3.5)); h=nz(np.cross(tt,t1))
        for j in range(m):
            v=.06+.76*(j+r.random()*.7)/m; q2,t2=t.at(B,v); s2=1 if j%2 else -1; d=nz(t2*.80+h*s2*(.62+r.normal(0,.10))+np.array([0,0,.22+r.normal(0,.20)])); sz=(1.28-.62*v)*(.45+.55*fino)*(1+r.normal(0,.13)); t.pon(q2,d,perp(d,r,[0,0,1]) if r.random()<.6 else perp(d,r),sz,c,0,.42,MITAD[int(r.random()<.5)],(q2,t2))
    t.H=H; t.R=R; t.denso=1; return t
def pino_velas(seed,H=20,R=4.9,n=104,low=.045):
    """la conífera grande del fondo: cónica, ramas largas que levantan la punta, forradas de velas erguidas"""
    t=Tree(seed); r=t.r; c=CI['pinc0']; P=t.branch([0,0,-.15],[r.normal(0,.010),r.normal(0,.010),1],H*.975,H*.0135,.016,22,0,wig=.010)
    q,tt=t.at(P,1-.9/H); a0=r.random()*3.14; [t.pon(q,tt,[math.cos(a0+k*1.57),math.sin(a0+k*1.57),0],1.35,c,0,.42,MITAD[k],(q,tt)) for k in range(2)]
    def velas(B,L,v0,paso,s0,s1):
        m=max(2,int(L*(1-v0)/paso))
        for j in range(m):
            v=v0+(1-v0)*(j+.25+r.random()*.5)/m; q2,t2=t.at(B,min(v,.985)); d=nz(t2*(.55+.45*v)+np.array([r.normal(0,.38),r.normal(0,.38),.58+r.normal(0,.20)])); t.pon(q2-d*.05,d,perp(d,r),(s0+(s1-s0)*v)*(1+r.normal(0,.13)),c,0,.46,MITAD[int(r.random()<.5)],(q2,t2))
        q2,t2=t.at(B,.90); d=nz(t2+np.array([0,0,.35])); nn=perp(d,r); t.pon(q2,d,nn,s1*1.12,c,0,.46,MITAD[0],(q2,t2)); t.pon(q2,d,nz(np.cross(d,nn)),s1*1.12,c,0,.46,MITAD[1],(q2,t2))
    for i in range(n):
        u=low+(.965-low)*(i/n)**.90; q,tt=t.at(P,u); az=i*2.399+r.normal(0,.40); L=R*1.10*(1.015-u)**.70*(1+r.normal(0,.17))*min(1,.62+(u-low)*3.2); L*=1.22 if r.random()<.12 else .62 if r.random()<.14 else 1.; L=max(L,.45); B=t.curva(q,rotv(tt,math.radians(86-36*u+r.normal(0,5)),az),L,.055*(1.12-u)+.010,.010,10,1,-.10,.95,.030); s1=.62+.24*min(1,L/3)
        velas(B,L,.14 if u<.5 else .08,.200,.66*(.7+.3*min(1,L/2)),s1); h=nz(np.cross(tt,B[-1]-B[0]))
        for j in range(int(L/.42)):                                   # manguito: acículas a lo largo de la rama
            v=.10+.82*(j+r.random()*.5)/max(1,int(L/.42)); q2,t2=t.at(B,v); d=nz(t2+r.normal(0,.10,3)); t.pon(q2,d,perp(d,r),.98*(1+r.normal(0,.1)),c,0,.52,MITAD[j%2],(q2,t2))
        for j in range(int(L*2.1)):
            v=.20+.68*(j+r.random()*.6)/max(1,int(L*2.1)); q2,t2=t.at(B,v); s2=1 if j%2 else -1; L2=L*.33*(1.15-v)*(1+r.normal(0,.2))+.25; C=t.curva(q2,nz(t2*.62+h*s2*.78),L2,.014,.007,4,2,0,.8,.04); velas(C,L2,.20,.25,.56,s1*.92)
    t.H=H; t.R=R; t.denso=1; return t
def pino_borlas(seed,H=18.5,R=3.0,base=.26):
    """pino de Monterrey: tronco a la vista, ramas en verticilos que suben y borlas de acículas largas en las puntas"""
    t=Tree(seed); r=t.r; c=CI['pinp0']; P=t.branch([0,0,-.15],[r.normal(0,.014),r.normal(0,.014),1],H*.975,H*.0125,.022,22,0,wig=.014)
    def borla(q,d,s,cr=1):
        nn=perp(d,r); k=int(r.random()*4); t.pon(q-d*s*.10,d,nn,s,c,0,1.0,CUARTO[k],(q,d)); 
        if cr: t.pon(q-d*s*.08,d,nz(np.cross(d,nn)),s*.95,c,0,1.0,CUARTO[(k+1)%4],(q,d))
    q,tt=t.at(P,1-.35/H); borla(q,tt,1.15); [borla(t.at(P,1-(.55+.35*k)/H)[0],nz(np.array([math.cos(k*2.2),math.sin(k*2.2),1.1])),.85) for k in range(4)]
    z=base*H; w=0
    while z<H*.955:
        u=z/H; k0=r.random()*6.28; m=4 if r.random()<.55 else 3
        for i in range(m):
            az=k0+i*6.283/m+r.normal(0,.22); L=R*1.12*(1.03-u)**.62*(.72+.55*r.random())*min(1,.45+(u-base)*2.6); L=max(L,.5); B=t.curva(P[0]*0+t.at(P,min(u+r.normal(0,.004),.985))[0],rotv(tt,math.radians(80-30*u+r.normal(0,6)),az),L,.040*(1.12-u)+.010,.009,8,1,-.10,1.25,.045); q2,t2=t.at(B,.93); borla(q2,nz(t2+np.array([0,0,.25])),.86*(.85+.3*r.random())); h=nz(np.cross(tt,B[-1]-B[0]))
            for j in range(int(2+L*3.0)):
                v=.34+.58*(j+r.random()*.7)/int(2+L*3.0); q3,t3=t.at(B,v); s2=1 if j%2 else -1; L2=(.30+.42*(1-v))*(1+r.normal(0,.2))*min(1.15,L/1.5); C=t.curva(q3,nz(t3*.70+h*s2*.72+np.array([0,0,.15])),L2,.011,.007,4,2,0,1.1,.06); q4,t4=t.at(C,.90); borla(q4,nz(t4+np.array([0,0,.3])),.74*(.85+.3*r.random()),r.random()<.45)
        z+=(.80-.36*u)*(1+r.normal(0,.12))
    t.H=H; t.R=R; t.fino=1; return t
def cedro(seed,H=17,R=4.4,n=100,low=.03):
    """cedro: repisas casi horizontales que se solapan, con las puntas colgando"""
    t=Tree(seed); r=t.r; c=CI['abet0']; c2=CI['cipm0']; P=t.branch([0,0,-.15],[r.normal(0,.015),r.normal(0,.015),1],H*.975,H*.0145,.012,20,0,wig=.012)
    q,tt=t.at(P,1-1.1/H); [t.pon(q,tt,[math.cos(k*1.05),math.sin(k*1.05),0],1.35,c2,0,.42,MITAD[k%2],(q,tt)) for k in range(3)]
    for i in range(n):
        u=low+(.97-low)*(i/n)**.92; q,tt=t.at(P,u); az=i*2.399+r.normal(0,.35); L=R*1.06*(1.02-u)**.72*(1+r.normal(0,.17))*min(1,.6+u*4); L=max(L,.4); B=t.curva(q,rotv(tt,math.radians(82-22*u+r.normal(0,5)),az),L,.045*(1.12-u)+.008,.005,8,1,.05,-.55,.03); h=nz(np.cross(tt,B[-1]-B[0])); m=max(2,int(L*2.4))
        for j in range(m):
            v=.16+.80*(j+.5*r.random())/m; q2,t2=t.at(B,v); s2=1 if j%2 else -1; d=nz(t2*.72+h*s2*.62*(1.1-v)+np.array([0,0,-.10+r.normal(0,.08)])); t.pon(q2,d,nz(np.array([0,0,1.])+t2*.18+r.normal(0,.16,3)),(1.22-.30*v)*(.55+.45*min(1,L/2))*(1+r.normal(0,.12)),c,2,.80,(.10,.90,0,1),(q2-np.array([0,0,.2]),t2))
            if j%2==0 and L>.9: d=nz(t2*.55+h*s2*.45+np.array([0,0,-.62])); t.pon(q2,d,perp(d,r),.82*(1+r.normal(0,.15)),c2,0,.42,MITAD[j%4//2],(q2,t2))
        q2,t2=t.at(B,.80); d=nz(t2+np.array([0,0,-.15])); t.pon(q2,d,nz(np.array([0,0,1.])+r.normal(0,.2,3)),1.0*(.6+.4*min(1,L/2)),c,2,.80,(.10,.90,0,1),(q2-np.array([0,0,.2]),t2))
    t.H=H; t.R=R; t.denso=1; return t
def alamo_invierno(seed,H=15,tallos=1,quin=2,ladeo=.03):
    """álamo sin hojas: tronco claro y haces de varas finas y onduladas casi verticales; a veces con bolas de quintral"""
    t=Tree(seed); r=t.r; cs=[PI_['vara0'],PI_['vara1']]
    for k in range(tallos):
        h=H*(1-.12*k)*(1+r.normal(0,.02)); a=r.random()*6.28; ln=ladeo+.07*k; P=t.branch([.22*k*math.cos(a),.22*k*math.sin(a),-.15],[ln*math.cos(a),ln*math.sin(a),1],h*.72,.115*(1-.2*k),.030,14,0,wig=.022,up=.06)
        Lp=h*.50; q,tt=t.at(P,(h-Lp)/(h*.72)*.985); a0=r.random()*3.14
        for j in range(2): b=a0+j*1.57; t.pon(q,tt,perp(tt,r,[math.cos(b),math.sin(b),0]),Lp*1.02,cs[(j+k)%2],5,.333)
        m=2 if tallos>1 else 4
        for j in range(m):
            u=.20+.62*(j+r.random()*.5)/m; q,tt=t.at(P,u); az=j*2.399+a0; z0=q[2]; Lb=min((h*1.0-z0)*(.66+.28*r.random()),6.6); d=rotv(tt,math.radians(9+9*r.random()),az); t.pon(q,d,perp(d,r),Lb,cs[j%2],5,.30)
        for j in range(quin if k==0 else quin//2): q,_=t.at(P,.42+.50*r.random()); quintral(t,q+r.normal(0,.10,3),.42+.34*r.random(),18)
    t.H=H; t.R=max(1.5,H*.115); return t
def zarza(seed,H=3.6,R=2.6,n=11):
    """maraña de zarza y ramas secas al pie del soto"""
    t=Tree(seed); r=t.r; c=CI['zarz0']
    for i in range(n): az=i*2.399; q=np.array([math.cos(az),math.sin(az),0.])*R*.62*math.sqrt((i+.5)/n); a=r.random()*3.14; h=H*(1.08-.35*(i/n))*(1+r.normal(0,.10)); t.pon(q,nz([r.normal(0,.10),r.normal(0,.10),1]),[math.cos(a),math.sin(a),0],h,c,4,1.15)
    t.H=H; t.R=R; return t
def shrub(seed,H=2.2,R=1.5,cells=('shru0',),n=16,size=.75,nl=8,up=.3):
    t=Tree(seed); r=t.r; cs=[CI[c] for c in cells]
    for i in range(n): az=i*2.399; a=math.radians(12+58*math.sqrt((i+.5)/n)); d=np.array([math.sin(a)*math.cos(az),math.sin(a)*math.sin(az),math.cos(a)]); L=1/math.sqrt((d[0]**2+d[1]**2)/R**2+d[2]**2/H**2)*(1+r.normal(0,.12)); B=t.branch([r.normal(0,.12),r.normal(0,.12),-.05],d,L*.92,.022,.005,7,1,wig=.07,up=up); t.leafs(B,nl,size,cs,.12,52)
    t.H=H; t.R=R; return t
def grassclump(seed,H=2.3,cells=('hier1','hier0'),n=9,w=1.0):
    t=Tree(seed); r=t.r
    for i in range(n): az=i*2.399; d=np.array([math.cos(az)*.18,math.sin(az)*.18,1.]); nn=nz(np.array([-math.sin(az),math.cos(az),.05])); t.cl.append((np.array([math.cos(az)*.12,math.sin(az)*.12,H*.47]),nz(d),nn,H*1.05*(1+r.normal(0,.08)),CI[cells[i%len(cells)]],3))
    t.H=H; t.R=w; return t
def palm(seed,trunk=.9,rt=.38,L=3.1,n=84,dry=16):
    t=Tree(seed); r=t.r; t.fr=[]
    P=np.array([[0,0,-.1+(trunk+.1)*k/6] for k in range(7)])+np.c_[np.linspace(0,.05,7),np.zeros(7),np.zeros(7)]; t.br.append((P,rt*(1+.10*np.sin(np.arange(7)*2.1)),0)); top=P[-1]
    for i in range(n+dry):
        k=i/n; az=i*2.39996+r.normal(0,.08); dr=i>=n; el=math.radians(86-74*(k**.85)) if not dr else math.radians(-30-30*r.random()); LL=L*(1+r.normal(0,.06))*(.76+.36*math.sin(math.pi*min(1,k*.75+.12))) if not dr else L*.36; bend=(1.15+.40*r.random())*(1.05-.42*k) if not dr else .5      # copa como la de las fotos: hojas que suben y se arquean, y el tronco a la vista
        t.fr.append((top+np.array([math.cos(az)*rt*.45,math.sin(az)*rt*.45,(.12-.30*min(k,1))]),az,el,LL,bend,(PI_['seca0'] if dr else PI_['palm0'] if r.random()<.75 else PI_['palm1']),r.normal(0,.35)))
    t.H=trunk+L*.8; t.R=L*.95; return t
def quintral(t,p,R=.5,n=16):
    r=t.r; c=CI['quin0']
    for i in range(n):      # de cada tres matas, una nace al otro lado y tapa el centro: si no, la bola se ve hueca como un aro
        d=nz(r.normal(0,1,3)+[0,0,.25]); den=i%3==0; t.cl.append((p-d*R*.62 if den else p+d*R*.15,d,nz(np.cross(d,r.normal(0,1,3))),R*(1.35 if den else 1.75)*(1+r.normal(0,.1)),c,0))
def poplar_bare(seed,H=14,R=1.8,quin=2,stems=2):
    t=Tree(seed); r=t.r; cs=[CI['rama0'],CI['rama1']]; r0=.125
    for k in range(stems):
        h=H*(1-.10*k)*(1+r.normal(0,.03)); a=r.random()*6.28; ln=.03+.10*k; P=t.branch([.16*k*math.cos(a),.16*k*math.sin(a),-.15],[ln*math.cos(a)+r.normal(0,.02),ln*math.sin(a)+r.normal(0,.02),1],h*.93,r0*(1-.18*k),.012,18,0,wig=.022,up=.12)
        m=int(24/stems**.35)
        for i in range(m):
            u=.24+.72*(i/m); q,tt=t.at(P,u); az=i*2.399+r.normal(0,.4); L=R*1.5*(1.10-u)**.5*(1+r.normal(0,.2)); d=rotv(tt,math.radians(26*(1+r.normal(0,.25))),az); B=t.branch(q,d,L*.75,.028*(1.15-u),.007,6,1,wig=.05,up=.45); q2,t2=t.at(B,.35); t.cl.append((q2,nz(t2+[0,0,.25]),nz(np.cross(t2,r.normal(0,1,3))),min(2.7,L*1.15),cs[i%2],4))
        t.cl.append((P[-3],nz(P[-1]-P[-3]),nz(np.cross(P[-1]-P[-3],r.normal(0,1,3))),2.2,cs[0],4)); t.cl.append((P[-3],nz(P[-1]-P[-3]),nz(np.cross(P[-1]-P[-3],r.normal(0,1,3))),2.2,cs[1],4))
        if k<2:
            for j in range(quin-k): q,_=t.at(P,.42+.42*r.random()); quintral(t,q+r.normal(0,.12,3),.38+.22*r.random(),14)
    t.H=H; t.R=R; return t
def bare(seed,H=12,R=3.4):
    t=broadleaf(seed,H,R,2.0,('rama0','rama1'),2.0,12,5,0,0,40,-.1); r=t.r
    for P,rad,l in list(t.br):
        if l==2: q,t2=t.at(P,.3); t.cl.append((q,nz(t2+[0,0,.15]),nz(np.cross(t2,r.normal(0,1,3))),1.7,CI['rama0'] if r.random()<.5 else CI['rama1'],4))
    return t
# ---------------------------------------------------------------- oclusión: transmitancia media hacia el cielo a través de la densidad de hojas
def occlusion(C,size,H,R,k=1.0,m=30):
    ext=max(R*1.25,.8); lo=np.array([-ext,-ext,-.3]); hi=np.array([ext,ext,H*1.05+.6]); g=np.zeros((m,m,m)); q=((C-lo)/(hi-lo)*m).astype(int).clip(0,m-1); np.add.at(g,(q[:,0],q[:,1],q[:,2]),size**2*.42); vs=(hi-lo)/m; dens=g/np.prod(vs)
    from scipy.ndimage import gaussian_filter
    dens=gaussian_filter(dens,.7); D=[]
    for i in range(26): z=.06+.94*(i+.5)/26; a=i*2.39996; s=math.sqrt(1-z*z); D.append((s*math.cos(a),s*math.sin(a),z))
    D=np.array(D); w=D[:,2]*.6+.4; T=np.zeros(len(C)); st=.35*(H/12)**.5
    for d,ww in zip(D,w):
        acc=np.zeros(len(C))
        for j in range(1,17): p=C+d*st*j; i3=((p-lo)/vs).astype(int); ok=np.all((i3>=0)&(i3<m),1); acc[ok]+=dens[i3[ok,0],i3[ok,1],i3[ok,2]]*st
        T+=ww*np.exp(-.5*k*acc)
    return T/w.sum()
class Mesh:
    def __init__(s): s.p=[];s.n=[];s.uv=[];s.x=[];s.i=[];s.c=0
    def add(s,p,n,ao,uv,x,idx):
        s.p.append(np.asarray(p,np.float32)); s.n.append(np.c_[np.clip(np.asarray(n)*127,-127,127),np.clip(np.asarray(ao)*255,0,255)-0.0]); s.uv.append(uv); s.x.append(x); s.i.append(np.asarray(idx).ravel()+s.c); s.c+=len(p)
    def pack(s):
        if not s.p: return b'',b'',0,0
        p=np.concatenate(s.p); n=np.concatenate(s.n); uv=np.concatenate(s.uv); x=np.concatenate(s.x); i=np.concatenate(s.i).astype(np.uint32); b=np.zeros(len(p),dtype=[('p','<f4',3),('n','i1',3),('ao','u1'),('uv','<u2',2),('x','u1',4)]); b['p']=p; b['n']=np.round(n[:,:3]); b['ao']=np.round(n[:,3]); b['uv']=np.round(np.clip(uv,0,1)*65535); b['x']=np.round(np.clip(x,0,255)); return b.tobytes(),i.tobytes(),len(p),len(i)
def build(t,lod,rs=None):
    """lod 0: todo; 1: ramas gruesas y un tercio de racimos ampliados; 2: racimos grandes"""
    r=np.random.default_rng(5); M=Mesh(); H,R=t.H,t.R; keep={0:3,1:1,2:0}[lod]
    dn=getattr(t,'denso',0)
    if t.cl:
        cl=[c if len(c)==9 else (*c,1.0,(0,1,0,1),None) for c in t.cl]; C=np.array([c[0]+c[1]*c[3]*(.45 if c[6]<1 else 0) for c in cl]); S=np.array([c[3]*math.sqrt(c[6])*(1. if c[6]==1 else 1.12) if c[5]!=5 else .5 for c in cl]); ao=occlusion(C,S,H,R,.8 if dn else 1.0,44 if dn else 30)
    # ramas
    vscale=1.0
    for P,rad,l in t.br:
        if l>keep or (lod>=1 and l==1 and rad[0]<.03): continue
        k=({0:10,1:4,2:3,3:3} if dn else {0:10,1:4,2:3,3:3} if hasattr(t,'fino') else {0:10,1:6,2:4,3:3})[l] if lod==0 else ({0:7,1:4}[min(l,1)] if lod==1 else 5); 
        if lod>=1 and len(P)>7: P=P[::2]; rad=rad[::2]
        T=nz(np.gradient(P,axis=0)); ref=np.array([.13,.97,.21]); A=nz(np.cross(T,ref)); B=np.cross(T,A); an=np.linspace(0,2*np.pi,k+1); rr=rad[:,None]*np.ones(k+1)
        if l==0: rr=rr*(1+.35*np.exp(-np.maximum(P[:,2:3],0)/.45))          # ensanche en la base
        N=A[:,None]*np.cos(an)[None,:,None]+B[:,None]*np.sin(an)[None,:,None]; V=P[:,None]+N*rr[...,None]; Ls=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
        uu=np.tile(np.linspace(0,1,k+1),(len(P),1)); vv=np.repeat(Ls[:,None]/16.0,k+1,1); wind=np.clip(np.linalg.norm(P[:,:2],axis=1)/max(R,.5)*.6+np.maximum(P[:,2],0)/H*.4,0,1)
        aoB=np.clip(.45+.55*(np.linalg.norm(P[:,:2],axis=1)/max(R,.5)),.35,1) if t.cl else np.ones(len(P))
        x=np.zeros((len(P),k+1,4)); x[...,0]=(wind*200)[:,None]; x[...,1]=0; x[...,2]=min(255,rad[0]*400); x[...,3]=0
        m=k+1; idx=[]; 
        for i in range(len(P)-1):
            a=np.arange(k)+i*m; idx.append(np.stack([a,a+1,a+m+1,a,a+m+1,a+m],1))
        M.add(V.reshape(-1,3),N.reshape(-1,3),np.repeat(aoB,m),np.c_[uu.ravel(),vv.ravel()%1.0 if vv.max()<1 else (vv.ravel()/max(1,vv.max()))],x.reshape(-1,4),np.concatenate(idx))
    nb=M.c
    # racimos: cuadrilátero doblado (2x2) para que no se vean planos de canto
    if t.cl:
        n=len(t.cl); sel=np.arange(n); sc=1.0
        largas=np.array([c[5]==5 for c in cl])
        if lod==1: sel=r.permutation(n)[:max(8,int(n*(.22 if n>1600 else .30)))]; sc=1.75 if n>1600 else 1.55
        if lod==2: sel=r.permutation(n)[:max(6,int(n*(.045 if n>1600 else .075 if n>900 else .11)))]; sc=2.7 if n>1600 else 2.35 if n>900 else 2.0
        if largas.any() and lod: sel=np.where(largas)[0]                       # los álamos conservan todas sus varas
        cen=np.array([0,0,H*.52]); 
        for j in sel:
            p,d,nn,s,cell,kind,asp,rc,eje=cl[j]; d=nz(d); nn=nz(nn-d*(nn@d)); sd=np.cross(d,nn)
            if kind==5:                                                                # vara larga: textura 3:1, a lo largo de x
                nl={0:8,1:4,2:2}[lod]; g=np.linspace(0,1,nl+1); U,V=np.meshgrid(np.array([-1.,0.,1.]) if lod==0 else np.array([-1.,1.]),g); X=p+(U*s*asp*.5)[...,None]*sd+(V*s)[...,None]*d+(np.abs(U)*.05*s*asp)[...,None]*nn; N=np.broadcast_to(nn,X.shape); ww=np.clip(np.linalg.norm(X[...,:2],axis=-1)/max(R,.5)*.35+np.maximum(X[...,2],0)/H*.55+V*.15,0,1)
                x=np.zeros(U.shape+(4,)); x[...,0]=ww*230; x[...,1]=cell; x[...,2]=(j*97)%256; x[...,3]=4; m=U.shape[1]; idx=[]
                for i in range(U.shape[0]-1):
                    for k in range(m-1): q=i*m+k; idx+=[(q,q+1,q+m+1),(q,q+m+1,q+m)]
                M.add(X.reshape(-1,3),N.reshape(-1,3),np.full(U.size,.55+.45*ao[j]),np.c_[.002+.996*V.ravel(),(U.ravel()+1)/2],x.reshape(-1,4),idx); continue
            s=s*sc if lod<2 else min(s*sc,R*1.1)
            org=p-d*s*(.10 if kind in(0,2,4) else .5 if kind in (3,) else 0); nv=3 if lod==0 else 2; nu=3 if lod==0 and (asp>.6 or s>1.5) else 2
            if lod==0 and s>1.9: nv=int(min(6,2+round(s/1.0)))
            g=np.linspace(0,1,nv); hw=s*asp*.5
            U,V=np.meshgrid(np.linspace(-1,1,nu),g); fold=(np.abs(U)*.16*asp-(V**2)*.10)*s if lod==0 else 0*U
            if kind==4: fold=fold*.3
            if kind==1: org=p+np.array([0,0,.5*s]); 
            if kind==3: org=p-d*s*.5
            if kind==1: Vt=1-V                                                     # cuelga: la raíz de la textura está arriba
            else: Vt=V
            X=org+(U*hw)[...,None]*sd+(V*s)[...,None]*d+fold[...,None]*nn; out=nz((X-cen)/np.array([R,R,H*.5])); nd=nn if nn@nz((p-cen)/np.array([R,R,H*.5]))>=0 else -nn; a=ao[j]
            if eje is None: N=nz(out*.72+nd*.45+np.array([0,0,.12])); aa=np.full(U.shape,a)
            else:                                                                      # follaje de una rama concreta: la normal sale del eje de la rama, así cada rama tiene su cara iluminada y su sombra
                q0,te=eje; te=nz(te); w_=X-q0; ra=w_-(w_@te)[...,None]*te; lr=np.linalg.norm(ra,axis=-1,keepdims=True); N=nz(out*.42+ra/np.maximum(lr,1e-6)*np.minimum(1,lr/(.30*s))*.55+nd*.35+np.array([0,0,.16])); aa=a*(.60+.40*np.clip(V*1.25,0,1))
            ww=np.clip(np.linalg.norm(X[...,:2],axis=-1)/max(R,.5)*.55+np.maximum(X[...,2],0)/H*.35+V*.12,0,1)
            x=np.zeros(U.shape+(4,)); x[...,0]=ww*230; x[...,1]=cell; x[...,2]=(j*97)%256; x[...,3]=3 if kind==4 else 1; m=U.shape[1]; idx=[]
            for i in range(U.shape[0]-1):
                for k in range(m-1): q=i*m+k; idx+=[(q,q+1,q+m+1),(q,q+m+1,q+m)]
            M.add(X.reshape(-1,3),N.reshape(-1,3),aa.ravel(),np.c_[rc[0]+(U.ravel()+1)/2*(rc[1]-rc[0]),1-(rc[2]+Vt.ravel()*(rc[3]-rc[2]))],x.reshape(-1,4),idx)
    if hasattr(t,'fr'):
        fr=t.fr if lod==0 else t.fr[::2] if lod==1 else t.fr[::4]
        for (p,az,el,L,bend,cell,tw) in fr:
            m={0:8,1:5,2:3}[lod]; W=L*(.34 if lod==0 else .40 if lod==1 else .54); u=np.linspace(0,1,m+1); h=np.array([math.cos(az),math.sin(az),0]); e=el-bend*u**1.35; dl=L/m; pts=[p]; 
            for i in range(m): em=(e[i]+e[i+1])/2; pts.append(pts[-1]+(h*math.cos(em)+np.array([0,0,math.sin(em)]))*dl)
            pts=np.array(pts); sd=np.array([-math.sin(az),math.cos(az),0]); T=nz(np.gradient(pts,axis=0)); N0=np.cross(T,sd); N0=np.where(N0[:,2:3]<0,-N0,N0); rows=[];nor=[];uv=[];xx=[]
            for i in range(m+1):
                c,s_=math.cos(tw*u[i]),math.sin(tw*u[i]); sdi=sd*c+N0[i]*s_; ni=N0[i]*c-sd*s_
                for w in (-1,0,1): rows.append(pts[i]+sdi*w*W*.5+ni*(-.0+abs(w)*W*.10*(1 if cell<2 else -.3))); nor.append(nz(ni*.8-sdi*w*.35+np.array([0,0,.35]))); uv.append((.0+u[i]*1.0,.5+w*.5)); xx.append((u[i]*255 if True else 0,cell,int(abs(az)*40)%256,2))
            idx=[]; 
            for i in range(m):
                for k in range(2): q=i*3+k; idx+=[(q,q+1,q+4),(q,q+4,q+3)]
            low=np.clip(.35+.65*(math.sin(el)*.5+.6),.25,1); aoo=np.repeat(np.clip(low*(.55+.45*u),0,1),3); M.add(np.array(rows),np.array(nor),aoo,np.array(uv),np.array(xx,float),idx)
    M.nb=nb; return M
SPEC={ # nombre: (lista de variantes), usado en site.py
 'euca':lambda:[eucalyptus(1),eucalyptus(2,20,4.2)],'schi':lambda:[schinus(3),schinus(44,13,4.7)],'broa':lambda:[broadleaf(4,13,5.2),broadleaf(5,11,4.6)],'ever':lambda:[broadleaf(6,10,4.2,1.8,('ever0',),.85,11,8,5,5,55,.05)],
 'popl':lambda:[poplar(7),poplar(8,14,1.6)],'cedr':lambda:[cedro(9,17,4.3),cedro(39,12,3.0,72)],'cipr':lambda:[cypress(10),cypress(11,11,2.3,1.25)],'mcar':lambda:[cipres(30,17,3.3),cipres(31,14,3.2,84,4),cipres(32,18,3.2,104,-4)],'cedd':lambda:[pino_velas(33),pino_velas(34,15,4.0,66)],'pino':lambda:[pino_borlas(12),pino_borlas(13,14,2.7,.18)],'oliv':lambda:[broadleaf(13,5.4,2.7,1.2,('oliv0',),.62,8,7,4,4,55,.1,.13,.10)],
 'shru':lambda:[shrub(14,2.2,1.5,('shru0','shru2')),shrub(15,1.5,1.2,('shru1',),14,.6,7)],'boug':lambda:[shrub(16,3.6,3.0,('boug0','shru0'),24,.95,9)],'pamp':lambda:[grassclump(17)],'palm':lambda:[palm(18,1.15,.46,4.0,66,12),palm(19,.40,.30,2.7,52,6)],'fenx':lambda:[palm(20,2.6,.50,4.2,104,28)],'seco':lambda:[bare(21)],'popi':lambda:[alamo_invierno(22,15,1,0),alamo_invierno(23,14,2,1,.05),alamo_invierno(24,16,1,2),alamo_invierno(25,14.5,2,0,.09)],'zarz':lambda:[zarza(40),zarza(41,4.4,2.8,13)],'mato':lambda:[shrub(25,3.0,2.0,('mato0',),20,1.25,6,.35),shrub(26,2.2,1.7,('mato0','shru1'),18,1.05,6,.3)]}
def main():
    vb=b'';ib=b'';man={}
    for k,f in SPEC.items():
        man[k]=[]
        for vi,t in enumerate(f()):
            L=[]
            for lod in range(3):
                M=build(t,lod); v,i,nv,ni=M.pack(); L.append(dict(v0=len(vb)//24,nv=nv,i0=len(ib)//4,ni=ni)); vb+=v; ib+=i
            man[k].append(dict(H=t.H,R=t.R,lod=L,ncl=len(t.cl))); print(k,vi,'racimos',len(t.cl),'tri',[l['ni']//3 for l in L],flush=True)
    open(OUT+'arboles_v.bin','wb').write(vb); open(OUT+'arboles_i.bin','wb').write(ib); json.dump(dict(cells=CELLS,palms=PALMS,spec=man),open(OUT+'arboles.json','w')); print('MB',len(vb)/1e6,len(ib)/1e6)
if __name__=='__main__': main()
