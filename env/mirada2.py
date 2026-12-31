"""Hacia dónde apunta el morro a lo largo de una trazada de trazada.py: el paso que viene y, antes de cruzarlo, ya el siguiente; con giros de guiñada suaves.
Con el dron muy inclinado un rumbo no basta, así que se guarda el eje del morro entero (tres números) cada 20 ms: L['mira'].
uso: mirada2.py pista@escala linea.json [salida.json] [clave=valor…]"""
import os
os.environ.setdefault('XLA_FLAGS','--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1')
import sys,json,math,numpy as np
sys.path.insert(0,'/home/claude/sim/env')
import jax,jax.numpy as jnp
from scipy.optimize import minimize
import vista
jax.config.update('jax_enable_x64',True)
OM=dict(cam=45.,rmax=230.,wr=.05,wa=.010,adel=.55,wsig=1.,wcam=.35,tcam=.55,lejos=1.8,it=600,nudo=.08,sal=0.,wbal=0.,suelta=.35)
def freno(V,A,k0=.14,k1=.055,k2=.0045): f0=A+[0,0,vista.G]; k=k0+k1*np.sqrt(np.linalg.norm(f0,axis=-1))+k2*np.linalg.norm(V,axis=-1); return f0+k[...,None]*V
def transporte(h,x0):
    """ejes que acompañan al empuje sin girar a su alrededor"""
    e=np.zeros_like(h); x=x0-(x0@h[0])*h[0]; e[0]=x/np.linalg.norm(x)
    for i in range(1,len(h)): x=e[i-1]-(e[i-1]@h[i])*h[i]; e[i]=x/np.linalg.norm(x)
    return e
def barrido(P,h,W,o,dt,e1,e2,NG=120):
    """el mejor giro de la mirada, mirándolos todos: una rejilla de 3° y programación dinámica en tres vueltas seguidas (se usa la de en medio). Con él no se cae en dar la vuelta por el lado malo"""
    n=len(h); pa=max(1,int(round(.04/dt))); ix=np.arange(0,3*n,pa); H3=np.tile(h,(3,1)); E1=transporte(H3,e1[0])[ix]; H=H3[ix]; E2=np.cross(H,E1); an=np.arange(NG)*2*np.pi/NG; cc,ss=math.cos(math.radians(o['cam'])),math.sin(math.radians(o['cam'])); D=pa*dt; j=ix%n
    e=(np.cos(an)[None,:,None]*E1[:,None]+np.sin(an)[None,:,None]*E2[:,None])*cc+H[:,None]*ss; J=sum(w[j][:,None]*rho(np.einsum('tac,tc->ta',e,g[j])) for w,g in W)*D; m=int(math.radians(o['rmax'])*D/(2*np.pi/NG)); de=np.arange(-m,m+1); cr=o['wr']*(de*2*np.pi/NG/D/3)**2*D*1.5
    F=J[0].copy(); B=np.zeros(J.shape,np.int8)
    for i in range(1,len(ix)): K=np.stack([np.roll(F,d) for d in de])+cr[:,None]; b=K.argmin(0); B[i]=de[b]; F=K[b,np.arange(NG)]+J[i]
    q=np.zeros(len(ix),int); q[-1]=F.argmin()
    for i in range(len(ix)-1,0,-1): q[i-1]=q[i]-B[i,q[i]%NG]
    ps=np.interp(np.arange(n,2*n),ix,q*2*np.pi/NG); F1=transporte(H3,e1[0])[n:2*n]; F2=np.cross(h,F1); x=np.cos(ps)[:,None]*F1+np.sin(ps)[:,None]*F2; r=np.unwrap(np.arctan2((x*e2).sum(1),(x*e1).sum(1))); k=np.ones(9)/9; return np.convolve(np.r_[r[:1].repeat(4),r,r[-1:].repeat(4)],k,'valid')
def pesos(falta,pre,o,xp=np):
    """cuánto cuenta el paso que toca (w1) y cuánto el siguiente (w2): el que toca, hasta casi cruzarlo; el siguiente entra poco a poco «adel» segundos antes"""
    su=lambda x: (lambda s: s*s*(3-2*s))(np.clip(x,0,1)); f=o['suelta']; w1=su((falta-.1*f)/(.9*f))*np.clip((o['lejos']*1.5-falta)/(o['lejos']*.5),.3,1); ad=np.minimum(o['adel'],np.maximum(1.2*pre,.6*o['adel'])) if pre is not None else o['adel']; w2=su((ad-falta)/np.maximum(ad-f*.7,1e-3))*o['wsig']; return w1,w2
def rho(co): th=2*(1-co); return th*th/(th*th+.8)*1.6+.12*th      # casi nada mientras el hueco esté a menos de 30° del centro; a 72°, el borde del cuadro, ya cuesta lo suyo
def mira(L,centros,cruces,o,DT=.02,dibuja=False):
    """centros: a dónde se mira para cada paso; cruces: cuándo se cruza (s desde el primer nudo). Vuelta cerrada"""
    Tv=float(np.sum(L['T'])); n=int(round(Tv/DT)); dt=Tv/n; t=np.arange(n)*dt; P,V,A=muestra(L,t); f=freno(V,A); h=f/np.linalg.norm(f,axis=1,keepdims=True); e1=transporte(h,V[0]/np.linalg.norm(V[0]))
    # lo que se han torcido los ejes tras una vuelta entera se reparte, y así la vuelta cierra
    e2=np.cross(h,e1); x=e1[-1]-(e1[-1]@h[0])*h[0]; x/=np.linalg.norm(x); hol=math.atan2(x@e2[0],x@e1[0]); N=len(centros); X=np.asarray(cruces); k=np.searchsorted(X,t+1e-9,side='right')%N; falta=(X[k]-t)%Tv; k2=(k+1)%N; pre=(X[k]-X[(k-1)%N])%Tv; ad=np.minimum(o['adel'],.75*pre)
    u=lambda C: (lambda r: r/np.maximum(np.linalg.norm(r,axis=1,keepdims=True),1e-6))(C-P); g1,g2=u(centros[k]),u(centros[k2]); gp=u(muestra(L,(t+o['tcam'])%Tv)[0])
    w1,w2=pesos(falta,pre,o)
    # rumbo de partida: hacia donde se irá dentro de un momento
    q0=barrido(P,h,[(w1,g1),(w2,g2),(o['wcam']*np.ones(n),gp)],o,dt,e1,e2); vueltas=round((q0[-1]-q0[0]+hol)/(2*np.pi)); nb=int(round(Tv/o['nudo'])); s_=np.arange(n)*nb/n; i=np.floor(s_).astype(int); y=s_-i; B=np.stack([(1-y)**3/6,(3*y**3-6*y*y+4)/6,(-3*y**3+3*y*y+3*y+1)/6,y**3/6],1); ix=np.stack([(i+d-1)%nb for d in range(4)],1); lin=(2*np.pi*vueltas-hol)*np.arange(n)/n
    cc,ss=math.cos(math.radians(o['cam'])),math.sin(math.radians(o['cam'])); E1,E2,H_,G1,G2,GP=[jnp.asarray(q) for q in (e1,e2,h,g1,g2,gp)]
    def cs(c):
        q=(c[ix]*B).sum(1); ps=q+lin; x=jnp.cos(ps)[:,None]*E1+jnp.sin(ps)[:,None]*E2; e=x*cc+H_*ss; J=(w1*rho((e*G1).sum(1))+w2*rho((e*G2).sum(1))+o['wcam']*rho((e*GP).sum(1))).mean(); r=(jnp.roll(ps,-1)-ps).at[-1].set(ps[0]+2*np.pi*vueltas-hol-ps[-1])/dt; al=(jnp.roll(r,-1)-r)/dt; J+=o['wr']*((r/3)**2).mean()+o['wa']*((al/20)**2).mean()+4*(jnp.maximum(jnp.abs(r)/math.radians(o['rmax'])-1,0)**2).mean()
        if o['wbal']: d=-jnp.cross(H_,x); up=H_*cc-x*ss; J+=o['wbal']*(d[:,2]**2/(d[:,2]**2+up[:,2]**2+.05)).mean()
        return J
    c0=np.interp(np.arange(nb)*n/nb,np.arange(n),q0-lin); f_=jax.jit(jax.value_and_grad(cs)); r=minimize(lambda y:tuple(np.asarray(k,float) for k in f_(y)),c0,jac=True,method='L-BFGS-B',options=dict(maxiter=int(o['it']),maxcor=25)); ps=(r.x[ix]*B).sum(1)+lin; x=np.cos(ps)[:,None]*e1+np.sin(ps)[:,None]*e2
    ra=np.degrees(np.diff(np.r_[ps,ps[0]+2*np.pi*vueltas-hol]))/dt; e=x*cc+h*ss; an=lambda g: np.degrees(np.arccos(np.clip((e*g).sum(1),-1,1)))
    return x,dict(coste=float(r.fun),guiñada=[round(float(v)) for v in np.percentile(np.abs(ra),[50,90,99,100])],a_cual=[round(float(v)) for v in np.percentile(an(g1)[falta>.25],[50,90])],antes=[round(float(v)) for v in np.percentile(np.array([an(u(centros[j][None]))[int(round(((X[j]-.35)%Tv)/dt))%n] for j in range(N)]),[50,80,100])]),dict(t=t,P=P,V=V,A=A,h=h,e=e,k=k,falta=falta)
def mira_salida(L,centros,cruces,yaw0,o,DT=.02):
    """la mirada desde la parrilla hasta que entra en la vuelta: empieza con el morro como está en la parrilla y acaba como va en la vuelta"""
    S=L['salida']; T=np.array(S['T']); tc=np.r_[0,np.cumsum(T)]; e=S['entra']; J=dict(T=S['T']+[1.],p=S['p']+[L['p'][e]],v=S['v']+[L['v'][e]],a=S['a']+[L['a'][e]]); n=int(round(tc[-1]/DT)); dt=tc[-1]/n; t=np.arange(n+1)*dt; P,V,A=muestra(J,np.minimum(t,tc[-1]-1e-9)); f=freno(V,A); f=np.where((t<.12)[:,None],f*np.array([0,0,1.]),f); h=f/np.linalg.norm(f,axis=1,keepdims=True)
    x0=np.array([math.cos(yaw0),math.sin(yaw0),0.]); e1=transporte(h,x0); e2=np.cross(h,e1); tl=np.r_[0,np.cumsum(L['T'])]; te=tl[e]; mi=np.array(L['mira']); nm=len(mi); Tv=tl[-1]; x1=mi[int(round(te/Tv*nm))%nm]; X=list(tc[np.array(S['pasos'])]) if len(S['pasos']) else []; r_=[k for k in range(len(cruces)) if cruces[k]>te-1e-6][:2]; ne=[k for k in range(len(cruces)) if cruces[k]<te-1e-6]; real=[i for i,k in enumerate(L['pasos'][:len(S['pasos'])]) if any(abs(tl[k]-c)<1e-6 for c in cruces)]; X=[X[i] for i in real]+[tc[-1]+cruces[k]-te for k in r_]; X=np.array(X); C=np.array([centros[k] for k in ne+r_]); C=C[-len(X):]
    k=np.minimum(np.searchsorted(X,t+1e-9,side='right'),len(X)-1); k2=np.minimum(k+1,len(X)-1); falta=X[k]-t; u=lambda C_: (lambda r: r/np.maximum(np.linalg.norm(r,axis=1,keepdims=True),1e-6))(C_-P); g1,g2=u(C[k]),u(C[k2]); w1,w2=pesos(falta,None,o); w1=w1*np.clip((t-.3)/.4,0,1)
    a1=math.atan2(x1@e2[-1],x1@e1[-1]); q=lambda g: np.unwrap(np.arctan2((g*e2).sum(1),(g*e1).sum(1))); b=q(g1); b0=np.interp(t,[0,.4,tc[-1]],[0,0,1]); 
    r1=mi[(int(round(te/Tv*nm))+1)%nm]; cc,ss=math.cos(math.radians(o['cam'])),math.sin(math.radians(o['cam'])); E1,E2,H_,G1,G2=[jnp.asarray(y) for y in (e1,e2,h,g1,g2)]; res=None
    for vu in (-1,0,1):
        a=a1+2*np.pi*vu
        def cs(y):
            ps=y; x=jnp.cos(ps)[:,None]*E1+jnp.sin(ps)[:,None]*E2; e_=x*cc+H_*ss; J_=(w1*rho((e_*G1).sum(1))+w2*rho((e_*G2).sum(1))).mean(); r=(ps[1:]-ps[:-1])/dt; al=(r[1:]-r[:-1])/dt; return J_+o['wr']*((r/3)**2).mean()+o['wa']*((al/20)**2).mean()+4*(jnp.maximum(jnp.abs(r)/math.radians(o['rmax'])-1,0)**2).mean()+200*(ps[:15]**2).mean()+200*(ps[-3:]-a)@(ps[-3:]-a)/3
        f_=jax.jit(jax.value_and_grad(cs)); r=minimize(lambda y:tuple(np.asarray(k,float) for k in f_(y)),np.linspace(0,a,n+1),jac=True,method='L-BFGS-B',options=dict(maxiter=1500,maxcor=30))
        if res is None or r.fun<res.fun-1e-6: res=r
    ps=res.x; x=np.cos(ps)[:,None]*e1+np.sin(ps)[:,None]*e2; return x,dict(coste=float(res.fun),guiñada=round(float(np.degrees(np.abs(np.diff(ps))).max()/dt)),cierre=round(float(np.degrees(np.arccos(np.clip(x[-1]@x1,-1,1)))),1))
def muestra(L,t):
    T=np.array(L['T']); p,v,a=[np.array(L[k]) for k in 'pva']; tc=np.r_[0,np.cumsum(T)]; t=np.asarray(t)%tc[-1]; i=np.clip(np.searchsorted(tc,t+1e-12,side='right')-1,0,len(T)-1); j=(i+1)%len(T); s=((t-tc[i])/T[i])[:,None]; H=T[i][:,None]; s2,s3,s4,s5=s*s,s**3,s**4,s**5
    f=[1-10*s3+15*s4-6*s5,s-6*s3+8*s4-3*s5,.5*s2-1.5*s3+1.5*s4-.5*s5,10*s3-15*s4+6*s5,-4*s3+7*s4-3*s5,.5*s3-s4+.5*s5]; d=[-30*s2+60*s3-30*s4,1-18*s2+32*s3-15*s4,s-4.5*s2+6*s3-2.5*s4,30*s2-60*s3+30*s4,-12*s2+28*s3-15*s4,1.5*s2-4*s3+2.5*s4]; g=[-60*s+180*s2-120*s3,-36*s+96*s2-60*s3,1-9*s+18*s2-10*s3,60*s-180*s2+120*s3,-24*s+84*s2-60*s3,3*s-12*s2+10*s3]
    C=[p[i],v[i]*H,a[i]*H*H,p[j],v[j]*H,a[j]*H*H]; return tuple(sum(c*x for c,x in zip(C,F))/H**n for n,F in enumerate((f,d,g)))
def pasos_de(pid,L):
    """a dónde se mira en cada paso que puntúa y cuándo se cruza: el centro de la puerta; en banderas y postes, por donde pasa la trazada"""
    a,_,e=pid.partition('@'); G=json.load(open(f'/home/claude/sim/env/geo/{a}_{e or 1}.json'))['puertas']; tc=np.r_[0,np.cumsum(L['T'])]; C,X=[],[]
    for g,k in zip(G,L['pasos']):
        if g.get('aux'): continue
        X.append(tc[k]); C.append(np.array(L['p'][k]) if g['k']=='h' else np.array([g['x'],g['y'],g['z']])+np.array(g['m'])*(g['i0']+g['ih'])/2*.9+.0*np.array(g['l']))
    return np.array(C),np.array(X)
if __name__=='__main__':
    pid,ini=sys.argv[1:3]; r=sys.argv[3:]; sal=r.pop(0) if r and '=' not in r[0] else None; o=dict(OM); o.update({k:float(v) for k,v in (q.split('=') for q in r)}); L=json.load(open(ini)); C,X=pasos_de(pid,L); x,i,_=mira(L,C,X,o); print(i)
    L['mira']=np.round(x,6).tolist(); L['cam']=o['cam']
    if 'salida' in L: pr=next(y for y in json.load(open('/home/claude/sim/env/geo/%s_%s.json'%(pid.split('@')[0],(pid.split('@')+['1'])[1])))['objetos'] if y['k']=='parrilla'); y,j=mira_salida(L,C,X,pr['yaw'],o); L['salida']['mira']=np.round(y,6).tolist(); print('salida',j)
    if sal: json.dump(L,open(sal,'w'))
