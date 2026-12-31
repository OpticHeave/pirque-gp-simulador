"""Trazada de referencia para el piloto automático: vuelta periódica de tiempo mínimo con quínticas de Hermite.
Límites: empuje específico, velocidad de giro, altura sobre el suelo y distancia a postes, telas, banderas y árboles. Los pasos pueden ser planos inclinados
(cubos y trampillas) y estar a cualquier altura; las ayudas de env/ayudas.json son puntos libres que dicen por dónde se da una vuelta.
uso: linea.py pista@escala empuje(m/s2) giro(rad/s) arrastre(1/m) vmax salida.json [anterior.json]; antes, geo.cjs escala"""
import os,sys,json,math,numpy as np
import jax,jax.numpy as jnp
from scipy.optimize import minimize
jax.config.update('jax_enable_x64',True)
R='/home/claude/sim/'; MARGEN=float(os.environ.get('MARGEN',.42)); PUNTOS=int(os.environ.get('PUNTOS',44))   # distancia a las telas y puntos de control por tramo: con pocos, a 80 km/h se colaba a través de una bandera
def carga(pid): a,_,e=pid.partition('@'); return json.load(open(f'{R}env/geo/{a}_{e or 1}.json')),json.load(open(R+'assets/sitio.json'))
class Linea:
    def __init__(s,pid,fmax,wmax,kd,vmax,K=PUNTOS):
        T,S=carga(pid); s.T=T; G=T['puertas']; s.M=len(G); s.fmax,s.wmax,s.kd,s.vmax=fmax,wmax,kd,vmax; s.vmin=4.2+.05*fmax; s.omax=5.; s.anda=1.; s.vn=math.sqrt(1.6*fmax);   # velocidad normal al plano de la puerta: que lo rebase con holgura
        s.c=np.array([[g['x'],g['y'],g['z']] for g in G],float); s.n,s.l,s.mm=[np.array([g[k] for g in G],float) for k in 'nlm']
        fis=np.array([g['k']!='h' for g in G]); aux=np.array([bool(g.get('aux')) for g in G]); inc=np.array([bool(g['inc']) for g in G]); s.fis=fis; s.vm=np.where(inc,3.,np.where(aux,2.,s.vn)); s.vm=np.where(aux|~(np.roll(aux,1)|np.roll(aux,-1)),s.vm,np.minimum(s.vm,4.))   # junto a una vuelta cerrada se puede cruzar más despacio
        def alto(g):   # de dónde a dónde se puede cruzar, a lo alto del plano
            if g.get('aux'): return g['i0'],g['ih']
            if g['k']=='h': return .60,min(g['h']-.4,3.2)
            if g['i0']: return g['i0']+MARGEN,g['ih']-MARGEN
            return min(.62,g['ih']*.32),min(1.62,g['ih']-.42)
        s.um=np.array([g['w'] if g.get('aux') else min(.55,g['iw']-MARGEN) if g['k']!='h' else max(.4,g['w']-1.1) for g in G]); s.z0,s.z1=np.array([alto(g) for g in G]).T
        # correcciones por puerta [lado, alto]: lo que el piloto automático se desvía ahí, cambiado de signo (AJUSTE=fichero.json)
        aj=json.load(open(os.environ['AJUSTE'])) if os.environ.get('AJUSTE') else {}; s.du=np.array([aj.get(str(i),[0,0])[0] for i in range(s.M)]); dz=np.array([aj.get(str(i),[0,0])[1] for i in range(s.M)]); s.z0=s.z0+dz; s.z1=s.z1+dz
        # cajas de las telas (mangas, travesaño y banderas) y, como postes, los tubos y los mástiles
        s.B=np.array([[q[2],q[3],q[9],q[12] if len(q)>12 else 0,q[4],q[5],q[6],q[7]] for q in T['col'] if q[0] in (3,5)])
        # postes, troncos, follaje y muros del lugar que quedan cerca de la vuelta (los mismos con los que choca el simulador)
        def cerca(x,y,r):
            d=1e9
            for i in range(s.M):
                a,b=s.c[i,:2],s.c[(i+1)%s.M,:2]; ab=b-a; t=np.clip(((x-a[0])*ab[0]+(y-a[1])*ab[1])/max(1e-6,ab@ab),0,1); d=min(d,math.hypot(x-a[0]-t*ab[0],y-a[1]-t*ab[1]))
            return d-r<11
        P_,E_,W_=[q[2:9] for q in T['col'] if q[0]==0],[],[]
        for q in S['col']:
            if q[0]==0 and (cerca(q[2],q[3],q[8]) or cerca(q[5],q[6],q[8])): P_.append(q[2:9])
            elif q[0]==2 and cerca(q[2],q[3],q[5]): E_.append(q[2:8])
            elif q[0]==1 and cerca(q[2],q[3],min(9,math.hypot(q[5],q[6]))): W_.append([q[2],q[3],q[9],0,q[4],q[5],q[6],q[7]])
        s.P=np.array(P_).reshape(-1,7); s.E=np.array(E_).reshape(-1,6)
        if W_: s.B=np.concatenate([s.B,np.array(W_)])
        cy,sy,ci,si=np.cos(s.B[:,2]),np.sin(s.B[:,2]),np.cos(s.B[:,3]),np.sin(s.B[:,3]); O=0*cy; s.BE=np.stack([np.stack([cy*ci,sy*ci,si],1),np.stack([-sy,cy,O],1),np.stack([-cy*si,-sy*si,ci],1)],1); s.BC=s.B[:,[0,1,4]]; s.BH=s.B[:,5:8]   # ejes, centro y medios lados
        s.K=K; t=(np.arange(K)+.5)/K; s.t=t
        # base de Hermite quíntica: p0 v0 a0 p1 v1 a1 (tiempo normalizado) y sus derivadas
        P=lambda c:np.polynomial.polynomial.Polynomial(c)
        H=[P([1,0,0,-10,15,-6]),P([0,1,0,-6,8,-3]),P([0,0,.5,-1.5,1.5,-.5]),P([0,0,0,10,-15,6]),P([0,0,0,-4,7,-3]),P([0,0,0,.5,-1,.5])]; s.H=[np.array([[h.deriv(d)(x) if d else h(x) for x in t] for h in H]) for d in range(4)]; s.J1=[np.array([h.deriv(3)(x) for h in H]) for x in (0.,1.)]
        s.f=jax.jit(jax.value_and_grad(s.coste)); s.e=jax.jit(s.muestras)
    def abre(s,x):
        M=s.M; T=jnp.exp(x[:M]); u=jnp.tanh(x[M:2*M])*s.um+s.du; z=s.z0+(s.z1-s.z0)*(.5+.5*jnp.tanh(x[2*M:3*M])); V=x[3*M:6*M].reshape(M,3)*10; A=x[6*M:9*M].reshape(M,3)*20; p=s.c+s.l*u[:,None]+s.mm*z[:,None]; return T,p,V,A
    def tramos(s,T,p,V,A,q,V1,A1):
        t=T[:,None]; S=jnp.stack([p,V*t,A*t*t,q,V1*t,A1*t*t],1); o=[jnp.einsum('mhc,hk->mkc',S,s.H[d])/(T[:,None,None]**d) for d in range(4)]; return o,jnp.einsum('mhc,h->mc',S,s.J1[0])/t**3,jnp.einsum('mhc,h->mc',S,s.J1[1])/t**3
    def muestras(s,x):
        T,p,V,A=s.abre(x); o,j0,j1=s.tramos(T,p,V,A,jnp.roll(p,-1,0),jnp.roll(V,-1,0),jnp.roll(A,-1,0)); return T,p,V,A,o,j0,j1
    def limites(s,T,o,w,suelo=.68):
        P,v,a,j=o; sp=jnp.sqrt((v**2).sum(-1)+1e-6); f=a+jnp.array([0,0,9.794])+s.kd*sp[...,None]*v; F=jnp.sqrt((f**2).sum(-1)+1e-6); h=f/F[...,None]; jp=j-(j*h).sum(-1,keepdims=True)*h; W=jnp.sqrt((jp**2).sum(-1)+1e-6)/F; dt=(T/s.K)[:,None]; R=lambda q:jnp.maximum(q,0.)**2
        c=0.; c+=(R(F/s.fmax-1)*dt).sum()*60; c+=(R(2.2-F)*dt).sum()*3; c+=(R(W/s.wmax-1)*dt).sum()*14; c+=(R(sp/s.vmax-1)*dt).sum()*60; c+=(R(suelo-P[...,2])*dt).sum()*60; c+=(R(P[...,2]-7.5)*dt).sum()*2; c+=(R(-.55-h[...,2])*dt).sum()*8
        # ni parones ni giros de morro que no se puedan volar
        c+=(R((s.vmin-sp)/s.vmin)*dt).sum()*40*s.anda; hv=v[...,0]**2+v[...,1]**2; om=jnp.abs(v[...,0]*a[...,1]-v[...,1]*a[...,0])/(hv+1.5); c+=(R(om/s.omax-1)*dt).sum()*14*s.anda
        q=P.reshape(-1,3); D=jnp.repeat(dt[:,0],s.K); e=jnp.abs(jnp.einsum('qkc,kac->qka',q[:,None]-s.BC,s.BE))-s.BH; sd=jnp.sqrt((jnp.maximum(e,0)**2).sum(-1)+1e-6)+jnp.minimum(e.max(-1),0); c+=(R((MARGEN-sd)/MARGEN)*D[:,None]).sum()*w
        if len(s.P): a0,ab=s.P[:,:3],s.P[:,3:6]-s.P[:,:3]; L2=np.maximum((ab**2).sum(1),1e-6); g=jnp.clip(((q[:,None]-a0)*ab).sum(-1)/L2,0,1); d=jnp.sqrt(((q[:,None]-a0-g[...,None]*ab)**2).sum(-1)+1e-6)-s.P[:,6]; c+=(R((.55-d)/.55)*D[:,None]).sum()*w
        if len(s.E): d=(jnp.sqrt((((q[:,None]-s.E[:,:3])/s.E[:,3:])**2).sum(-1)+1e-6)-1)*s.E[:,3:].min(1); c+=(R((.45-d)/.45)*D[:,None]).sum()*w
        return c
    def coste(s,x,w):
        T,p,V,A,o,j0,j1=s.muestras(x); c=s.limites(T,o,w); R=lambda q:jnp.maximum(q,0.)**2
        # hay que cruzar cada puerta de frente y sin saltos bruscos de sacudida
        vn=(V*s.n).sum(1)/jnp.sqrt((V**2).sum(1)+1e-3); c+=(R(jnp.where(s.fis,.80,.35)-vn)).sum()*6; c+=(R(1-(V*s.n).sum(1)/s.vm)).sum()*20; c+=1e-5*((jnp.roll(j1,1,0)-j0)**2).sum()/s.M
        return T.sum()+c
    # salida: de parado en la parrilla a la vuelta lanzada, que se alcanza en la puerta E
    def salida(s,x,E=3,it=700):
        # si la primera puerta mira hacia la parrilla hay que rebasarla y dar la vuelta: se añade un punto libre detrás de ella
        o=next(o for o in s.T['objetos'] if o['k']=='parrilla'); p0,V0,A0=[np.asarray(q) for q in s.abre(x)[1:]]; s0=np.array([[o['x'],o['y'],.10]]); X=int(((s.c[0]-s0[0])@s.n[0])<0); f0,w0,o0=s.fmax,s.wmax,s.omax; s.fmax,s.wmax,s.omax=.8*f0,.75*w0,.8*o0
        sg=np.sign((s0[0]-s.c[0])@s.l[0]) or 1.; pm=s.c[0]-s.n[0]*5+sg*s.l[0]*4+np.array([0,0,2.2]); n=E+1+X; cat=jnp.concatenate; Z=np.zeros((1,3))
        def ab(y):
            i=0; T=jnp.exp(y[:n]); i=n; u=jnp.tanh(y[i:i+E])*s.um[:E]+s.du[:E]; i+=E; z=s.z0[:E]+(s.z1-s.z0)[:E]*(.5+.5*jnp.tanh(y[i:i+E])); i+=E; V=y[i:i+3*(E+X)].reshape(E+X,3)*10; i+=3*(E+X); A=y[i:i+3*(E+X)].reshape(E+X,3)*20; i+=3*(E+X)
            p=s.c[:E]+s.l[:E]*u[:,None]+s.mm[:E]*z[:,None]; p=cat([pm[None]+y[i:i+3][None]*3,p]) if X else p; return T,cat([s0,p]),cat([Z,V]),cat([np.array([[0,0,4.]]),A]),cat([p,p0[E:E+1]]),cat([V,V0[E:E+1]]),cat([A,A0[E:E+1]])
        SU=np.full((n,s.K),.6); SU[0]=np.clip(.09+(s.t-.12)*1.6,.09,.6); h=lambda q:jnp.maximum(q,0)**2
        def cs(y,w): T,p,V,A,q,V1,A1=ab(y); oo,j0,j1=s.tramos(T,p,V,A,q,V1,A1); g=V1[X:X+E]; nn=(g*s.n[:E]).sum(1); vn=nn/jnp.sqrt((g**2).sum(1)+1e-3); return T.sum()+s.limites(T,oo,w,SU)+h(1-nn/s.vm[:E]).sum()*30+h(jnp.where(s.fis[:E],.80,.35)-vn).sum()*6+1e-5*((j1[:-1]-j0[1:])**2).sum()/E
        x=np.asarray(x); M=s.M; y=np.concatenate([[np.log(1.8)]*(1+X),x[:E]+.1,x[M:M+E],x[2*M:2*M+E],np.zeros(3*X),x[3*M:3*M+3*E]*.8,np.zeros(3*X),x[6*M:6*M+3*E]*.6,np.zeros(3*X)]); f=jax.jit(jax.value_and_grad(cs))
        for w in (10.,120.): r=minimize(lambda q:tuple(np.asarray(k,float) for k in f(q,w)),y,jac=True,method='L-BFGS-B',options=dict(maxiter=it,maxcor=30)); y=r.x
        s.fmax,s.wmax,s.omax=f0,w0,o0; T,p,V,A,*_=[np.asarray(k) for k in ab(y)]; return r.fun,dict(T=np.round(T,5).tolist(),p=np.round(p,4).tolist(),v=np.round(V,4).tolist(),a=np.round(A,3).tolist(),entra=E)
    def inicio(s,rng):
        M=s.M; p=s.c+s.mm*((s.z0+s.z1)/2)[:,None]; q=np.roll(p,-1,0); r=np.roll(p,1,0); d=np.linalg.norm(q-p,axis=1); al=np.arccos(np.clip((s.n*np.roll(s.n,-1,0)).sum(1),-1,1)); T=np.where(d<2.5,(d+al*.8)/7+.02,(d+al*3.0+1.5)/9); dv=(q-r); dv/=np.linalg.norm(dv,axis=1)[:,None]+1e-6; v=s.n*.7+.3*dv; v*=8/np.linalg.norm(v,axis=1)[:,None]; x=np.concatenate([np.log(T),rng.normal(0,.15,M),rng.normal(0,.15,M),(v/10).ravel(),np.zeros(3*M)]); return x
    def de(s,J):
        p=np.array(J['p']); u=((p-s.c)*s.l).sum(1); q=((p-s.c)*s.mm).sum(1); A=lambda v:np.arctanh(np.clip(v,-.985,.985)); return np.concatenate([np.log(J['T']),A((u-s.du)/s.um),A((q-s.z0)/(s.z1-s.z0)*2-1),(np.array(J['v'])/10).ravel(),(np.array(J['a'])/20).ravel()])
    def resuelve(s,sem=0,it=700,J=None):
        rng=np.random.default_rng(sem); x=s.inicio(rng) if J is None else s.de(J); m=None
        for w,n in (((4,it//3),(120,it)) if J is None else ((30,it//4),(120,it))): r=minimize(lambda y:tuple(np.asarray(k,float) for k in s.f(y,float(w))),x,jac=True,method='L-BFGS-B',options=dict(maxiter=n,maxcor=30)); x=r.x
        return x,r.fun
def informe(L,x):
    T,p,V,A,(P,v,a,j),*_=[np.asarray(q) if not isinstance(q,list) else [np.asarray(k) for k in q] for q in L.e(x)]; sp=np.linalg.norm(v,axis=2); f=a+[0,0,9.794]+L.kd*sp[...,None]*v; F=np.linalg.norm(f,axis=2); h=f/F[...,None]; W=np.linalg.norm(j-(j*h).sum(-1,keepdims=True)*h,axis=2)/F
    q=P.reshape(-1,3); e=abs(np.einsum('qkc,kac->qka',q[:,None]-L.BC,L.BE))-L.BH; sd=np.linalg.norm(np.maximum(e,0),axis=2)+np.minimum(e.max(-1),0); ab=L.P[:,3:6]-L.P[:,:3]; g=np.clip(((q[:,None]-L.P[:,:3])*ab).sum(-1)/np.maximum((ab**2).sum(1),1e-6),0,1); dp=np.linalg.norm(q[:,None]-L.P[:,:3]-g[...,None]*ab,axis=2)-L.P[:,6]; de=(np.linalg.norm((q[:,None]-L.E[:,:3])/L.E[:,3:],axis=2)-1)*L.E[:,3:].min(1)
    hv=v[...,0]**2+v[...,1]**2; om=abs(v[...,0]*a[...,1]-v[...,1]*a[...,0])/(hv+1.5)
    return dict(vmin=sp.min(),morro=om.max(),postes=dp.min(),hojas=de.min(),vuelta=T.sum(),vmed=float((sp.mean(1)*T).sum()/T.sum()),vmax=sp.max(),fmax=F.max(),wmax=W.max(),zmin=P[...,2].min(),holgura=sd.min(),largo=float((sp.mean(1)*T).sum()))
if __name__=='__main__':
    pid=sys.argv[1]; fm,wm,kd,vm=map(float,sys.argv[2:6]); L=Linea(pid,fm,wm,kd,vm); m=None
    a7=sys.argv[7] if len(sys.argv)>7 else ''; J=json.load(open(a7)) if a7.endswith('.json') else None   # solución anterior de la que partir, o semilla
    for sem in ([0] if J else [int(a7)] if a7 else range(3)):
        x,c=L.resuelve(sem,J=J); i=informe(L,x)
        if m is None or c<m[1]: m=(x,c,i)
    L.anda=0.; cs,sal=L.salida(m[0]); T,p,V,A=L.abre(m[0]); print(pid,fm,'coste',round(m[1],2),{k:round(float(v),2) for k,v in m[2].items()},'salida',round(cs,2),round(sum(sal['T']),2),flush=True)
    json.dump({'pista':pid.partition('@')[0],'T':np.round(np.asarray(T),5).tolist(),'p':np.round(np.asarray(p),4).tolist(),'v':np.round(np.asarray(V),4).tolist(),'a':np.round(np.asarray(A),3).tolist(),'salida':sal,'coste':round(float(m[1]),3),'info':{k:round(float(v),3) for k,v in m[2].items()}},open(sys.argv[6],'w'))
