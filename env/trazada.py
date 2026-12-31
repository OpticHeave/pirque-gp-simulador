"""Trazada suave por los pasos de una pista. La curva es la de menor latigazo (derivada cuarta) que pasa por sus puntos en los tiempos dados: sale continua hasta la derivada
sexta, así que ni el gas ni los giros dan saltos en ningún sitio. Lo que se busca son los puntos y los tiempos.
  carrera:     el menor tiempo dentro de unos límites de fuerza y de giro (los de un piloto de primera, sacados de vuelos reales; ver calibra.py)
  aprendizaje: a ritmo tranquilo, con el gas y los giros lo más parejos posible
En los dos, pegada a banderas y postes: solo se deja el margen pedido. El que calcula ve la vuelta entera, así que cada giro ya cuenta con el obstáculo siguiente.
uso: trazada.py pista@escala partida.json salida.json [clave=valor…]"""
import os
os.environ.setdefault('XLA_FLAGS','--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1'); os.environ.setdefault('OMP_NUM_THREADS','1')
import sys,json,math,time,numpy as np
sys.path.insert(0,'/home/claude/sim/env')
import jax,jax.numpy as jnp
from jax.scipy.linalg import cho_factor,cho_solve
from scipy.optimize import minimize
jax.config.update('jax_enable_x64',True)
R='/home/claude/sim/'; g0=9.794
P=np.polynomial.polynomial.Polynomial
def base(grado=7,orden=4):
    """polinomios de Hermite: valor y tres derivadas en cada extremo"""
    A=np.zeros((8,8))
    for d in range(4):
        for x,f in ((0.,d),(1.,4+d)): A[f]=[ (math.factorial(k)/math.factorial(k-d)*x**(k-d) if k>=d else 0.) for k in range(8)]
    return [P(c) for c in np.linalg.inv(A).T]
HB=base()
def integral(p): q=p.integ(); return q(1.)-q(0.)
Q4=np.array([[integral(a.deriv(4)*b.deriv(4)) for b in HB] for a in HB])
OP=dict(fmax=45.,fmin=4.,wmax=9.,amax=140.,dfmax=350.,vmax=30.,margen=.32,mposte=.32,suelo=.40,techo=7.5,incl=115.,pieza=.16,K=8,snap=2e-9,cruce=45.,vn=2.5,wt=1.,it=900,k0=.14,k1=.055,k2=.0045,jerk=0.,mar_z=.28,zona=.35,ancho=4.2,wf=60.,ww=30.,wa=8.,wc=1.,wq=60.,q4=155.,q6=205.,q8=262.,q10=305.,q13=355.,ve=0.,gmax=97.,tve=1.,rmin=0.,vmin=0.,wp=0.,fondo=0.,punta=0.,salto=0.)
class Curva:
    def __init__(s,pid,o,G=None,col=None,sitio=True):
        s.o=o; a,_,e=pid.partition('@')
        if G is None: T=json.load(open(f'{R}env/geo/{a}_{e or 1}.json')); G,col,s.T=T['puertas'],T['col'],T
        s.G=G; s.M=len(G); s.c=np.array([[g['x'],g['y'],g['z']] for g in G],float); s.n,s.l,s.m=[np.array([g[k] for g in G],float) for k in 'nlm']; s.aux=np.array([bool(g.get('aux')) for g in G]); s.inc=np.array([bool(g.get('inc')) for g in G]); s.h=np.array([g['k']=='h' for g in G])
        s.cv=s.c+s.m*np.array([(g['i0']+g['ih'])/2 for g in G])[:,None]*.9; s.ventanas(col); s.obstaculos(col,sitio); s.K=int(o['K']); t=(np.arange(s.K)+.5)/s.K; s.t=t; s.B=[np.array([[ (p.deriv(d) if d else p)(x) for x in t] for p in HB]) for d in range(5)]
    def tope(s,g,col):
        """hasta dónde se puede subir en un paso por fuera (sobre su base): «punta» metros por debajo de la punta de la bandera o del poste que se rodea y, si va por encima de algo, al menos «salto» metros sobre ello"""
        e=[g[k]+g['l'][i]*g.get('borde',0) for i,k in enumerate('xy')]; h=[q[7] for q in col if q[0]==0 and math.hypot(q[2]-q[5],q[3]-q[6])<.05 and math.hypot(q[2]-e[0],q[3]-e[1])<.35]+[q['z']+q['h'] for q in getattr(s,'T',{}).get('objetos',[]) if q['k']=='bandera' and math.hypot(q['x']-e[0],q['y']-e[1])<.35]; o=s.o
        return max(max(h)-o['punta']-g['z'] if h else 0,o['salto'] if g['z']>0 or not h else 0)
    def ventanas(s,col):
        """por dónde se puede cruzar cada paso: u, a lo ancho; z, a lo alto (en ejes del paso)"""
        o=s.o; U,Z=[],[]
        for g in s.G:
            if g.get('aux'): U.append((-g['w'],g['w'])); Z.append((g['i0'],g['ih'])); continue
            if g['k']=='h':
                a,b=-g['w'],g['w']; pe=g.get('pega',0); m=o['zona']      # pegada a la bandera o al poste: solo el margen
                if pe<0: a,b=a+m,min(b-m,a+o['ancho'])
                elif pe>0: a,b=max(a+m,b-o['ancho']),b-m
                else: a,b=a+m,b-m
                U.append((a,b)); Z.append((max(o['suelo'],g.get('piso',0)*0+(o['mar_z']+.0 if g['z']>0 else o['suelo'])),min(g['h']-.3,4.6,s.tope(g,col) if o['salto'] else 9.))); continue
            if g['k']=='b': U.append((-(g['iw']-o['margen']),g['iw']-o['margen'])); Z.append((o['suelo'],2.6)); continue
            U.append((-(g['iw']-o['margen']),g['iw']-o['margen'])); Z.append((max(g['i0']+o['mar_z'] if g['i0'] else 0,0 if g.get('inc') or g['z']>0 else o['suelo'],o['mar_z']+(.0 if g['z']>0 else 0)),g['ih']-o['mar_z']-.04))
        s.U=np.array(U,float); s.Z=np.array(Z,float); s.vn=np.where(s.inc,1.5,np.where(s.aux,.8,s.o['vn']))
    def obstaculos(s,col,sitio):
        B=[[q[2],q[3],q[9],q[12] if len(q)>12 else 0,q[4],q[5],q[6],q[7]] for q in col if q[0] in (3,5)]; Pt=[q[2:9] for q in col if q[0]==0]; E=[]
        if sitio:
            S=json.load(open(R+'assets/sitio.json')); x0,y0=s.c[:,:2].min(0)-7; x1,y1=s.c[:,:2].max(0)+7; dentro=lambda x,y,r: x0-r<x<x1+r and y0-r<y<y1+r
            for q in S['col']:
                if q[0]==0 and (dentro(q[2],q[3],q[8]) or dentro(q[5],q[6],q[8])): Pt.append(q[2:9])
                elif q[0]==2 and dentro(q[2],q[3],q[5]): E.append(q[2:8])
                elif q[0]==1 and dentro(q[2],q[3],min(9,math.hypot(q[5],q[6]))): B.append([q[2],q[3],q[9],0,q[4],q[5],q[6],q[7]])
        for g in s.G:      # las banderas que se pasan por cualquier lado se rodean, no se saltan por encima
            if g['k']=='b': Pt+=[q[:5]+[7.]+q[6:] for q in Pt if q[0]==q[3] and q[1]==q[4] and math.hypot(q[0]-g['x'],q[1]-g['y'])<.3]
        s.P=np.array(Pt,float).reshape(-1,7); s.E=np.array(E,float).reshape(-1,6); B=np.array(B,float).reshape(-1,8); cy,sy,ci,si=np.cos(B[:,2]),np.sin(B[:,2]),np.cos(B[:,3]),np.sin(B[:,3]); O=0*cy
        s.BE=np.stack([np.stack([cy*ci,sy*ci,si],1),np.stack([-sy,cy,O],1),np.stack([-cy*si,-sy*si,ci],1)],1); s.BC=B[:,[0,1,4]]; s.BH=B[:,5:8]
    # ---------------------------------------------------------------- reparto en piezas y curva de menor latigazo
    def reparte(s,T):
        """cuántas piezas lleva cada tramo"""
        s.np=np.maximum(2,np.round(np.asarray(T)/s.o['pieza']).astype(int)); s.N=int(s.np.sum()); s.ini=np.r_[0,np.cumsum(s.np)][:-1]; s.tr=np.repeat(np.arange(s.M),s.np); libre=np.ones(s.N,bool); libre[s.ini]=False; s.il=np.where(libre)[0]
        i=np.arange(s.N); j=(i+1)%s.N; s.ix=np.stack([3*i,3*i+1,3*i+2,3*j,3*j+1,3*j+2],1); s.j=j
    def pon(s,n):
        """el reparto de una trazada ya guardada (.npz)"""
        s.np=np.asarray(n).astype(int); s.N=int(s.np.sum()); s.ini=np.r_[0,np.cumsum(s.np)][:-1]; s.tr=np.repeat(np.arange(s.M),s.np); l=np.ones(s.N,bool); l[s.ini]=False; s.il=np.where(l)[0]; i=np.arange(s.N); j=(i+1)%s.N; s.ix=np.stack([3*i,3*i+1,3*i+2,3*j,3*j+1,3*j+2],1); s.j=j
    def nudos(s,x):
        M=s.M; T=jnp.exp(x[:M]); u=s.U[:,0]+(s.U[:,1]-s.U[:,0])*jax.nn.sigmoid(x[M:2*M]); z=s.Z[:,0]+(s.Z[:,1]-s.Z[:,0])*jax.nn.sigmoid(x[2*M:3*M]); p=s.c+s.l*u[:,None]+s.m*z[:,None]; W=x[3*M:].reshape(-1,3); q=jnp.zeros((s.N,3)).at[s.ini].set(p).at[s.il].set(W); return T,q,(T/s.np)[s.tr]
    def deriv(s,q,H):
        """velocidad, aceleración y tirón en cada nudo: los que hacen mínimo el latigazo de toda la vuelta"""
        Hm=H.mean(); r=H/Hm; e=jnp.stack([r**0,r,r**2,r**3]*2,1); Mi=e[:,:,None]*Q4*e[:,None,:]*(r**-7)[:,None,None]; D=[1,2,3,5,6,7]; A=jnp.zeros((3*s.N,3*s.N)).at[s.ix[:,:,None],s.ix[:,None,:]].add(Mi[:,D][:,:,D]); b=Mi[:,D,0][:,:,None]*q[:,None,:]+Mi[:,D,4][:,:,None]*q[s.j][:,None,:]; b=jnp.zeros((3*s.N,3)).at[s.ix].add(b); X=-cho_solve(cho_factor(A+1e-12*jnp.eye(3*s.N)),b).reshape(s.N,3,3); return X/jnp.array([Hm,Hm**2,Hm**3])[None,:,None]
    def curva(s,x):
        T,q,H=s.nudos(x); D=s.deriv(q,H); h=H[:,None]; S=jnp.stack([q,D[:,0]*h,D[:,1]*h**2,D[:,2]*h**3,q[s.j],D[s.j,0]*h,D[s.j,1]*h**2,D[s.j,2]*h**3],1); return T,q,H,D,[jnp.einsum('nec,ek->nkc',S,s.B[d])/(H[:,None,None]**d) for d in range(5)]
    # ---------------------------------------------------------------- fuerzas, giros y distancias
    def mecanica(s,o_):
        """fuerza de los motores por kilo, con el freno del aire (lineal, más el del cuerpo metido en el chorro), y su dirección, giro y aceleración de giro"""
        p,v,a,j,n=o_; o=s.o; sp=jnp.sqrt((v**2).sum(-1)+1e-6); f0=a+jnp.array([0,0,g0]); F0=jnp.sqrt((f0**2).sum(-1)+1e-6); k=o['k0']+o['k1']*jnp.sqrt(F0)+o['k2']*sp; f=f0+k[...,None]*v; F=jnp.sqrt((f**2).sum(-1)+1e-6); h=f/F[...,None]; f1=j+k[...,None]*a; dF=(f1*h).sum(-1); w=(f1-dF[...,None]*h)/F[...,None]; f2=n+k[...,None]*j; al=(f2-(f2*h).sum(-1,keepdims=True)*h)/F[...,None]-2*(dF/F)[...,None]*w; N=lambda y: jnp.sqrt((y**2).sum(-1)+1e-8); return sp,F,h,dF,N(w),N(al)
    def holguras(s,q):
        e=jnp.abs(jnp.einsum('qkc,kac->qka',q[:,None]-s.BC,s.BE))-s.BH; b=jnp.sqrt((jnp.maximum(e,0)**2).sum(-1)+1e-8)+jnp.minimum(e.max(-1),0); a0,ab=s.P[:,:3],s.P[:,3:6]-s.P[:,:3]; L2=np.maximum((ab**2).sum(1),1e-6); g=jnp.clip(((q[:,None]-a0)*ab).sum(-1)/L2,0,1); d=jnp.sqrt(((q[:,None]-a0-g[...,None]*ab)**2).sum(-1)+1e-8)-s.P[:,6]; h=(jnp.sqrt((((q[:,None]-s.E[:,:3])/s.E[:,3:])**2).sum(-1)+1e-6)-1)*s.E[:,3:].min(1) if len(s.E) else None; return b,d,h
    def coste(s,x,w):
        o=s.o; T,q,H,D,S=s.curva(x); p,v,a,j,n=S; dt=(H/s.K)[:,None]; Rr=lambda y: jnp.maximum(y,0.)**2; sp,F,h,dF,W,Al=s.mecanica(S); c=o['wt']*T.sum()
        c+=(Rr(F/o['fmax']-1)*dt).sum()*o['wf']+(Rr(1-F/o['fmin'])*dt).sum()*10+(Rr(W/o['wmax']-1)*dt).sum()*o['ww']+(Rr(Al/o['amax']-1)*dt).sum()*o['wa']+(Rr(jnp.abs(dF)/o['dfmax']-1)*dt).sum()*o['wa']+(Rr(sp/o['vmax']-1)*dt).sum()*60
        c+=(Rr(math.cos(math.radians(o['incl']))-h[...,2])*dt).sum()*20+(Rr((o['suelo']-p[...,2])/.3)*dt).sum()*w+(Rr(p[...,2]-o['techo'])*dt).sum()*4+o['snap']*((n**2).sum(-1)*dt).sum()+o['jerk']*((j**2).sum(-1)*dt).sum()
        Pq=p.reshape(-1,3); d1=jnp.broadcast_to(dt,(s.N,s.K)).reshape(-1); b,ta,ho=s.holguras(Pq); c+=(Rr((o['margen']-b)/o['margen'])*d1[:,None]).sum()*w+(Rr((o['mposte']-ta)/o['mposte'])*d1[:,None]).sum()*w
        if ho is not None: c+=(Rr((.45-ho)/.45)*d1[:,None]).sum()*w
        V=D[s.ini,0]; vn=(V*s.n).sum(1); sv=jnp.sqrt((V**2).sum(1)+1e-4); cm=jnp.asarray(np.where(s.aux,.17,np.where(s.inc,.70,math.cos(math.radians(o['cruce']))))); c+=Rr(cm-vn/sv).sum()*12*o['wc']+Rr(1-vn/s.vn).sum()*3
        if o['wq']: c+=o['wq']*s.sostenido(H,sp,v,a)
        return c+s.extra(x,T,q,H,D,S,(sp,F,h,dF,W,Al),dt,w)
    def extra(s,x,T,q,H,D,S,ME,dt,w):
        o=s.o; c=s.encara(T,q,H,S[0],ME[2],dt) if o['ve'] else 0.; Rr=lambda y: jnp.maximum(y,0.)**2
        if o['rmin']: v,a=S[1],S[2]; cr=jnp.sqrt((jnp.cross(v,a)**2).sum(-1)+1e-6); c+=(Rr(o['rmin']*cr/(ME[0]**3+.4)-1)*dt).sum()*8     # radio más cerrado que se admite
        if o['wp']: v,a=S[1],S[2]; cr=jnp.sqrt((jnp.cross(v,a)**2).sum(-1)+1e-6); c+=(Rr(cr/(ME[0]**2+.3)/o['wp']-1)*dt).sum()*10     # lo más deprisa que gira la marcha (rad/s): la cámara tiene que poder seguirla
        if o['vmin']: c+=(Rr(1-ME[0]/o['vmin'])*dt).sum()*12
        return c+s.hondo(S[0])
    def hondo(s,p):
        """los pasos que van por fuera se cruzan de verdad: al menos «fondo» metros a cada lado de su plano, para que cuenten aunque el dron recorte"""
        f=s.o['fondo']; k=np.array([m for m in range(s.M) if s.G[m]['k'] in 'hb' and not s.aux[m]],int)
        if not f or not len(k): return 0.
        ab=not hasattr(s,'Ep'); i=np.asarray(s.ini)[k][:,None]; ix=lambda j: j%s.N if ab else np.clip(j,0,s.N-1); d=lambda j: ((p[ix(j)]-jnp.asarray(s.c[k])[:,None,None])*jnp.asarray(s.n[k])[:,None,None]).sum(-1).reshape(len(k),-1); Rr=lambda y: jnp.maximum(y,0.)**2
        return 4*(Rr(1-d(i+np.arange(3)).max(1)/f)+Rr(1+d(i-1-np.arange(3)).min(1)/f)).sum()
    def encara(s,T,q,H,p,h,dt):
        """que el paso que viene se vea: con la cámara inclinada y el dron frenando de morro arriba, la puerta se sale por abajo. gmax: ángulo entre el empuje y la puerta a partir del que se pierde"""
        M=s.M; ab=not hasattr(s,'Ep'); re=[m for m in range(M) if not s.aux[m]]; ob=[]
        for k in range(M+(0 if ab else 1)): c=[m for m in re if m>(k if ab else k-1)]; ob.append(c[0] if c else (re[0] if ab else -1))
        ob=np.array(ob); tr=s.tr; tm=jnp.concatenate([jnp.zeros(1),jnp.cumsum(H)]); tc=tm[s.ini]; Tv=tm[-1]; t=(tm[:-1][:,None]+H[:,None]*jnp.asarray(s.t)); o1=ob[tr]; f1=(tc[np.maximum(o1,0)][:,None]-t); f1=f1%Tv if ab else jnp.where((o1<0)[:,None],Tv-t,f1); pr=np.array([max([m for m in re if m<=k] or [re[-1] if ab else -1]) for k in (range(M) if ab else range(-1,M))]) ; f0=t-tc[np.maximum(pr[tr],0)][:,None]; f0=f0%Tv if ab else jnp.where((pr[tr]<0)[:,None],t,f0)
        C=jnp.where(jnp.asarray(s.h)[:,None],q[s.ini],jnp.asarray(s.cv)); fin=jnp.asarray(s.fin[0]) if not ab else C[0]; g=jnp.where((o1<0)[:,None],fin,C[np.maximum(o1,0)])[:,None]-p; g=g/jnp.sqrt((g**2).sum(-1,keepdims=True)+1e-4); co=(g*h).sum(-1); v=jnp.clip((f1-.10)/.12,0,1)*jnp.clip((f0-.08)/.12,0,1)*jnp.clip((s.o['tve']+.3-f1)/.3,.25,1); return s.o['ve']*(jnp.maximum(math.cos(math.radians(s.o['gmax']))-co,0.)**2*v*dt).sum()
    def sostenido(s,H,sp,v,a):
        """cuánto se gira la marcha en ventanas de 0,4 a 1,3 s: un giro muy cerrado se aguanta un instante, no una vuelta entera"""
        cr=jnp.cross(v,a); wp=(jnp.sqrt((cr**2).sum(-1)+1e-6)/(sp**2+.5)).reshape(-1); d=jnp.repeat(H/s.K,s.K,total_repeat_length=s.N*s.K); Tv=d.sum(); C=jnp.concatenate([jnp.zeros(1),jnp.cumsum(wp*d)]); t=jnp.concatenate([jnp.zeros(1),jnp.cumsum(d)]); t2=jnp.concatenate([t,t[1:]+Tv]); C2=jnp.concatenate([C,C[1:]+C[-1]]); c=0.; o=s.o; ta=t[:-1]
        for w,k in ((.4,'q4'),(.6,'q6'),(.8,'q8'),(1.,'q10'),(1.3,'q13')): g=jnp.interp(ta+w,t2,C2)-C[:-1]; c+=(jnp.maximum(g/math.radians(o[k])-1,0.)**2*d).sum()
        return c
    # ---------------------------------------------------------------- partida, búsqueda y salida
    def de(s,J):
        """partida: cualquier trazada en el formato del simulador (T, p, v, a en sus nudos). Se busca cuándo cruza cada paso de ahora, en orden, y se mete en su ventana"""
        import vista; T0=np.array(J['T']); p,v,a=[np.array(J[k]) for k in 'pva']; n0=len(T0); tc=np.r_[0,np.cumsum(T0)]; Tv=tc[-1]
        def en(t):
            t=np.asarray(t)%Tv; i=np.clip(np.searchsorted(tc,t+1e-9,side='right')-1,0,n0-1); q=np.zeros((len(t),3))
            for k in np.unique(i): m=i==k; j=(k+1)%n0; q[m]=vista.hermite(p[k],v[k],a[k],p[j],v[j],a[j],T0[k],(t[m]-tc[k])/T0[k])[0]
            return q
        dt=.004; t=np.arange(0,2.02*Tv,dt); Q=en(t); x=[]; t0=None
        for m in range(s.M):
            r=Q-s.c[m]; d=r@s.n[m]; u=r@s.l[m]; z=r@s.m[m]; j=np.where((d[:-1]<0)&(d[1:]>=0))[0]; fu=np.maximum(np.maximum(s.U[m,0]-u[j],u[j]-s.U[m,1]),0)+np.maximum(np.maximum(s.Z[m,0]-z[j],z[j]-s.Z[m,1]),0); lejos=j[fu<4.6]; j=j[fu<(2.2 if s.aux[m] else 1.5)]
            if t0 is None: j=j[:1] if len(j) else np.array([0]); x.append(t[j[0]]); t0=x[0]; continue
            j=j[t[j]>x[-1]+.02]
            if s.G[m]['k']=='b' or s.h[m] and (not len(j) or t[j[0]]>x[-1]+.4*Tv): j=lejos[t[lejos]>x[-1]+.02]     # la de partida pasaba más lejos del poste
            assert len(j),('no cruza el paso',m); x.append(t[j[0]])
        x=np.array(x); T=np.diff(np.r_[x,x[0]+Tv]); assert (T>0).all(),T; s.reparte(T); tk=np.concatenate([x[m]+T[m]*np.arange(s.np[m])/s.np[m] for m in range(s.M)]); q=en(tk); c=q[s.ini]; u=((c-s.c)*s.l).sum(1); z=((c-s.c)*s.m).sum(1); f=lambda y,L: (lambda k: np.log(k/(1-k)))(np.clip((y-L[:,0])/(L[:,1]-L[:,0]),.04,.96)); return np.r_[np.log(T),f(u,s.U),f(z,s.Z),q[s.il].ravel()]
    def busca(s,x,pasos=((8,.35),(60,.35),(300,1.)),di=False):
        f=jax.jit(jax.value_and_grad(s.coste)); t0=time.time()
        for w,k in pasos:
            r=minimize(lambda y: tuple(np.asarray(q,float) for q in f(y,float(w))),x,jac=True,method='L-BFGS-B',options=dict(maxiter=int(s.o['it']*k),maxcor=25,maxfun=int(s.o['it']*k*1.3)))
            x=r.x
            if di: print('  w',w,'coste',round(r.fun,3),'it',r.nit,'%.0f s'%(time.time()-t0),flush=True)
        s.fun=r.fun; return x
    def informe(s,x):
        T,q,H,D,S=[y if isinstance(y,list) else np.asarray(y) for y in s.curva(x)]; sp,F,h,dF,W,Al=[np.asarray(y) for y in s.mecanica(S)]; b,ta,ho=s.holguras(np.asarray(S[0]).reshape(-1,3)); w=np.repeat(H/s.K,s.K); pc=lambda y: '/'.join(f'{v:.1f}' for v in cuantil(np.asarray(y).ravel(),w,(.1,.5,.9,.99,1.))); L=float((sp*(H/s.K)[:,None]).sum())
        return dict(vuelta=round(float(T.sum()),2),largo=round(L,1),v=pc(sp),F=pc(F),giro=pc(np.degrees(W)),acgiro=pc(Al),dF=pc(np.abs(dF)),incl=pc(np.degrees(np.arccos(np.clip(h[...,2],-1,1)))),tela=round(float(b.min()),2),poste=round(float(ta.min()),2) if ta.size else None,hoja=round(float(ho.min()),2) if ho is not None else None,zmin=round(float(np.asarray(S[0])[...,2].min()),2),coste=round(float(s.fun),2))
    def exporta(s,x,cada=2):
        """al formato del simulador (posición, velocidad y aceleración en muchos nudos): «cada» trozos por pieza. pasos: en qué nudo se cruza cada paso"""
        T,q,H,D,_=s.curva(x); T,q,H,D=[np.asarray(y) for y in (T,q,H,D)]; h=H[:,None]; S=np.stack([q,D[:,0]*h,D[:,1]*h**2,D[:,2]*h**3,q[s.j],D[s.j,0]*h,D[s.j,1]*h**2,D[s.j,2]*h**3],1); u=np.arange(cada)/cada; o=[np.einsum('nec,ek->nkc',S,np.array([[(b.deriv(d) if d else b)(y) for y in u] for b in HB]))/(H[:,None,None]**d) for d in range(3)]
        return dict(T=np.round(np.repeat(H/cada,cada),8).tolist(),p=np.round(o[0].reshape(-1,3),7).tolist(),v=np.round(o[1].reshape(-1,3),6).tolist(),a=np.round(o[2].reshape(-1,3),5).tolist(),pasos=(s.ini*cada).tolist())
class Salida(Curva):
    """de parado en la parrilla a la vuelta lanzada, que se alcanza al cruzar el paso E con la misma posición, velocidad, aceleración y tirón que lleva allí la vuelta"""
    def __init__(s,pid,o,c,x,E=3,J0=None):
        super().__init__(pid,o); T,q,H,D=[np.asarray(y) for y in c.curva(x)[:4]]; k=c.ini[E]; s.Ep=E; s.fin=(q[k],D[k]); pr=next(y for y in s.T['objetos'] if y['k']=='parrilla'); s.p0=np.array([pr['x'],pr['y'],.10]); s.yaw0=pr['yaw']; s.Gt=s.G
        for n in ('c','n','l','m','aux','inc','h','U','Z','vn','cv'): setattr(s,n,getattr(s,n)[:E])
        s.M=E; s.x0=(T,q,H,D); s.cu=c; s.xl=x
    def reparte(s,T): s.np=np.maximum(3,np.round(np.asarray(T)/s.o['pieza']).astype(int)); s.N=int(s.np.sum()); s.ini=np.cumsum(s.np)[:-1]; s.tr=np.repeat(np.arange(s.Ep+1),s.np); li=np.ones(s.N,bool); li[0]=False; li[s.ini]=False; s.il=np.where(li)[0]; i=np.arange(s.N); s.ix=np.stack([3*i+d for d in range(6)],1); s.j=i+1
    def nudos(s,x):
        E=s.Ep; T=jnp.exp(x[:E+1]); u=s.U[:,0]+(s.U[:,1]-s.U[:,0])*jax.nn.sigmoid(x[E+1:2*E+1]); z=s.Z[:,0]+(s.Z[:,1]-s.Z[:,0])*jax.nn.sigmoid(x[2*E+1:3*E+1]); p=s.c+s.l*u[:,None]+s.m*z[:,None]; q=jnp.zeros((s.N+1,3)).at[0].set(s.p0).at[s.N].set(s.fin[0]).at[s.ini].set(p).at[s.il].set(x[3*E+1:].reshape(-1,3)); return T,q,(T/s.np)[s.tr]
    def deriv(s,q,H):
        n=s.N; Hm=H.mean(); r=H/Hm; e=jnp.stack([r**0,r,r**2,r**3]*2,1); Mi=e[:,:,None]*Q4*e[:,None,:]*(r**-7)[:,None,None]; D=[1,2,3,5,6,7]; A=jnp.zeros((3*n+3,3*n+3)).at[s.ix[:,:,None],s.ix[:,None,:]].add(Mi[:,D][:,:,D]); b=Mi[:,D,0][:,:,None]*q[:-1][:,None,:]+Mi[:,D,4][:,:,None]*q[1:][:,None,:]; b=jnp.zeros((3*n+3,3)).at[s.ix].add(b); es=jnp.array([Hm,Hm**2,Hm**3])[:,None]
        d0=jnp.array([[0,0,0],[0,0,3.],[0,0,0]])*es; d1=jnp.asarray(s.fin[1])*es; I=np.arange(3,3*n); b=-(b[I]+A[I][:,:3]@d0+A[I][:,3*n:]@d1); X=cho_solve(cho_factor(A[I][:,I]+1e-12*jnp.eye(len(I))),b); return jnp.concatenate([d0,X,d1]).reshape(n+1,3,3)/es[None]
    def curva(s,x):
        T,q,H=s.nudos(x); D=s.deriv(q,H); h=H[:,None]; S=jnp.stack([q[:-1],D[:-1,0]*h,D[:-1,1]*h**2,D[:-1,2]*h**3,q[1:],D[1:,0]*h,D[1:,1]*h**2,D[1:,2]*h**3],1); return T,q,H,D,[jnp.einsum('nec,ek->nkc',S,s.B[d])/(H[:,None,None]**d) for d in range(5)]
    def coste(s,x,w):
        o=s.o; T,q,H,D,S=s.curva(x); p,v,a,j,n=S; dt=(H/s.K)[:,None]; Rr=lambda y: jnp.maximum(y,0.)**2; sp,F,h,dF,W,Al=s.mecanica(S); c=o['wt']*T.sum(); ts=(jnp.cumsum(H)-H)[:,None]+H[:,None]*jnp.asarray(s.t); su=jnp.clip(.09+(ts-.10)*1.3,.09,o['suelo'])
        c+=(Rr(F/o['fmax']-1)*dt).sum()*60+(Rr(1-F/6.)*dt).sum()*10+(Rr(W/(.8*o['wmax'])-1)*dt).sum()*30+(Rr(Al/(.8*o['amax'])-1)*dt).sum()*8+(Rr(sp/o['vmax']-1)*dt).sum()*60+(Rr(.05-h[...,2])*dt).sum()*20+(Rr((su-p[...,2])/.2)*dt).sum()*w+(Rr(p[...,2]-o['techo'])*dt).sum()*4+o['snap']*((n**2).sum(-1)*dt).sum()+o['jerk']*((j**2).sum(-1)*dt).sum()+(s.encara(T,q,H,p,h,dt) if o['ve'] else 0.)
        Pq=p.reshape(-1,3); d1=jnp.broadcast_to(dt,(s.N,s.K)).reshape(-1); b,ta,ho=s.holguras(Pq); c+=(Rr((o['margen']-b)/o['margen'])*d1[:,None]).sum()*w+(Rr((o['mposte']-ta)/o['mposte'])*d1[:,None]).sum()*w
        V=D[s.ini,0]; vn=(V*s.n).sum(1); sv=jnp.sqrt((V**2).sum(1)+1e-4); cm=jnp.asarray(np.where(s.aux,.17,np.where(s.inc,.70,math.cos(math.radians(o['cruce']))))); return c+Rr(cm-vn/sv).sum()*12+Rr(1-vn/s.vn).sum()*3+s.hondo(p)
    def parte(s,J=None,k=1.):
        """de la parrilla al primer paso en recta, y desde ahí por el camino de la vuelta, más despacio al principio. k: cuánto más despacio"""
        T,q,H,D=s.x0; Tl=T[:s.Ep]; r0=s.p0-s.c[0]; vuelta=r0@s.n[0]>1.; T0=np.r_[2.7 if vuelta else 1.9,Tl*np.linspace(1.35,1.05,s.Ep)]*k; s.reparte(T0); P=[]; c=s.cu; pa=c.ini[:s.Ep+1]; p1=q[pa[0]]
        for m in range(s.Ep+1):
            u=np.arange(s.np[m])/s.np[m]
            if m==0 and vuelta:     # la parrilla está al otro lado de la puerta de salida: se pasa por fuera de ella, se da la vuelta y se cruza
                e=1. if r0@s.l[0]>0 else -1.; C=s.c[0]+[0,0,.9]; W=np.array([s.p0,C+s.l[0]*e*1.9+s.n[0]*1.5,C+s.l[0]*e*1.8-s.n[0]*.7,C+s.l[0]*e*.9-s.n[0]*1.6,p1]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(W,axis=0),axis=1))]; P.append(np.stack([np.interp(u**1.25*d[-1],d,W[:,i]) for i in range(3)],1))
            elif m==0: P.append(s.p0+(p1-s.p0)*(u**1.6)[:,None]+np.array([0,0,1.])*(np.sin(np.pi*u)*.25)[:,None])
            else: k=np.arange(pa[m-1],pa[m]+1); a=(k-k[0])/(k[-1]-k[0]); P.append(np.stack([np.interp(u,a,q[k][:,i]) for i in range(3)],1))
        P=np.concatenate(P); r=P[s.ini]-s.c; f=lambda y,L: (lambda k: np.log(k/(1-k)))(np.clip((y-L[:,0])/(L[:,1]-L[:,0]),.04,.96)); return np.r_[np.log(T0),f((r*s.l).sum(1),s.U),f((r*s.m).sum(1),s.Z),P[s.il].ravel()]
    def exporta(s,x,cada=2,pasos=None):
        T,q,H,D,_=s.curva(x); T,q,H,D=[np.asarray(y) for y in (T,q,H,D)]; h=H[:,None]; S=np.stack([q[:-1],D[:-1,0]*h,D[:-1,1]*h**2,D[:-1,2]*h**3,q[1:],D[1:,0]*h,D[1:,1]*h**2,D[1:,2]*h**3],1); u=np.arange(cada)/cada; o=[np.einsum('nec,ek->nkc',S,np.array([[(b.deriv(d) if d else b)(y) for y in u] for b in HB]))/(H[:,None,None]**d) for d in range(3)]
        return dict(T=np.round(np.repeat(H/cada,cada),8).tolist(),p=np.round(o[0].reshape(-1,3),7).tolist(),v=np.round(o[1].reshape(-1,3),6).tolist(),a=np.round(o[2].reshape(-1,3),5).tolist(),entra=int(pasos[s.Ep]),pasos=(s.ini*cada).tolist())
def reabre(pid,npz,**k):
    """una trazada ya calculada, lista para volver a sacarla o para seguir desde ella"""
    d=np.load(npz,allow_pickle=False); o=dict(OP)
    if 'o' in d: o.update(json.loads(str(d['o'])))
    o.update(k); c=Curva(pid,o); c.pon(d['np']); return c,d['x'],o
def con_salida(pid,o,c,x,L,E=3,di=False,**k):
    o2=dict(o); o2.update(k); me=None
    for e,f in ((E,1.),(E,1.35),(E+1,1.1),(E-1,1.2),(E+2,1.2)):     # si la búsqueda se atasca, se prueba con otra partida
        if e>=c.M: continue
        s=Salida(pid,o2,c,x,e); y=s.busca(s.parte(k=f),pasos=((10,.5),(150,1.)),di=di); t=float(np.exp(y[:e+1]).sum()); nota=s.fun-t
        if me is None or nota<me[0]: me=(nota,s,y)
        if nota<1.5: break
    s,y=me[1:]; s.fun=float(s.fun); L['salida']=s.exporta(y,pasos=L['pasos']); T,q,H,D,S=s.curva(y); sp,F,h,dF,W,Al=[np.asarray(v) for v in s.mecanica(S)]; print('salida %.2f s, coste %.2f, v máx %.1f, F máx %.1f, giro máx %.0f °/s'%(float(T.sum()),s.fun,sp.max(),F.max(),np.degrees(W.max()))); return L
def mas_suave(o): return dict(fmax=.88*o['fmax'],margen=o['margen']+.07,mposte=o['mposte']+.05)     # la salida no cuenta para el tiempo de vuelta: con algo más de holgura
def cuantil(y,w,qs): i=np.argsort(y); c=np.cumsum(w[i]); return [float(y[i][min(len(y)-1,np.searchsorted(c,q*c[-1]))]) for q in qs]

if __name__=='__main__':
    pid,ini,sal=sys.argv[1:4]; o=dict(OP); o.update({k:float(v) for k,v in (q.split('=') for q in sys.argv[4:])}); J=json.load(open(ini)); J=J if 'T' in J else J[0]; c=Curva(pid,o); x=c.busca(c.de(J),di=True); print(c.informe(x)); np.savez(sal[:-5]+'.npz',np=c.np,x=x,o=json.dumps(o)); L=c.exporta(x); L.update(pista=pid.split('@')[0],info=c.informe(x)); con_salida(pid,o,c,x,L,**mas_suave(o)); json.dump(L,open(sal,'w'))
