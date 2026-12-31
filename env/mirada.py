"""Hacia dónde mira el morro a lo largo de una trazada: lo que haría una persona, que en cuanto pasa una puerta busca la siguiente con la cámara. Devuelve el rumbo cada DTR segundos (periódico) y la inclinación de cámara.
Minimiza el ángulo entre el eje de la cámara y el paso siguiente, el balanceo del horizonte y los giros bruscos de morro."""
import sys,json,math,numpy as np
sys.path.insert(0,'/home/claude/sim/env')
import jax,jax.numpy as jnp
jax.config.update('jax_enable_x64',True)
from scipy.optimize import minimize
from vista import *
DTR=.02
def mira(L,pasos,cam=math.radians(28),wroll=.5,wrate=.05,wacc=.004,wslip=3.,slip=55.,it=400,vis=1.6,nada=None):
    t,P,V,A,tc=vuelta(L,DTR); n=len(t); C=pasos.centro(L); X=tc[:-1][pasos.i]; Tv=tc[-1]; sig=np.searchsorted(X,t,side='right')%len(C); falta=(X[sig]-t)%Tv
    c=.565/.495; f=A+[0,0,G]+(.12+c*.008*np.linalg.norm(V,axis=1))[:,None]*V; z=f/np.linalg.norm(f,axis=1,keepdims=True)
    pv=np.unwrap(np.arctan2(V[:,1],V[:,0])); hv=np.hypot(V[:,0],V[:,1]); vueltas=round((pv[-1]-pv[0])/(2*np.pi)); pv=np.unwrap(np.arctan2(V[:,1],V[:,0]))
    r=C[sig]-P; D=np.linalg.norm(r,axis=1); r=r/np.maximum(D,1e-6)[:,None]
    W=np.clip((vis*1.6-falta)/(vis*.6),.25,1)*np.clip((falta-.08)/.2,0,1); rv=V/np.maximum(np.linalg.norm(V,axis=1,keepdims=True),1e-6)
    # rumbo de partida: hacia el paso siguiente, sin separarse mucho de la marcha y suavizado
    cc,ss=math.cos(cam),math.sin(cam); z_,r_,rv_,pv_,W_=[jnp.asarray(q) for q in (z,r,rv,pv,W)]
    def ejes(ps):
        h=jnp.stack([jnp.cos(ps),jnp.sin(ps),0*ps],1); y=jnp.cross(z_,h); y=y/jnp.sqrt((y**2).sum(1,keepdims=True)+1e-8); x=jnp.cross(y,z_); return x*cc+z_*ss,-y,z_*cc-x*ss
    def cs(q):
        ps=pv_+q; e,d,u=ejes(ps); co=(e*r_).sum(1); th2=2*(1-co); J=(W_*th2/(1+th2/1.6)).mean()
        roll=jnp.arctan2(d[:,2],u[:,2]); J+=wroll*(roll**2).mean()
        J+=wslip*(jnp.maximum(jnp.abs(q)-math.radians(slip),0)**2).mean()
        dp=(jnp.roll(ps,-1)-ps); dp=jnp.arctan2(jnp.sin(dp),jnp.cos(dp))/DTR; J+=wrate*.01*(dp**2).mean()+wacc*.01*(((jnp.roll(dp,-1)-dp)/DTR)**2).mean()
        J+=.02*(q**2).mean(); return J
    f_=jax.jit(jax.value_and_grad(cs)); q=np.zeros(n); q=minimize(lambda y:tuple(np.asarray(k,float) for k in f_(y)),q,jac=True,method='L-BFGS-B',options=dict(maxiter=it,maxcor=20)); ps=pv+q.x
    h=np.c_[np.cos(ps),np.sin(ps)]; dp=np.angle(np.exp(1j*np.diff(ps)))/DTR; return h,dict(coste=q.fun,giro=np.degrees(np.abs(dp)).max(),giro90=np.degrees(np.percentile(np.abs(dp),90)),desliz=np.degrees(np.abs(q.x)).max())
if __name__=='__main__':
    L=json.load(open(sys.argv[1])); L=L if 'T' in L else L[0]; pa=Pasos(); o={k:float(v) for k,v in (q.split('=') for q in sys.argv[2:])}; cams=[o.pop('cam')] if 'cam' in o else [20,28,36]
    for c in cams:
        h,i=mira(L,pa,cam=math.radians(c),**o); q=analiza(L,pa,h=h,cam=math.radians(c),dt=DTR); resumen(q,f"{sys.argv[1].split('/')[-1]} cám {c}"); print('  ',{k:round(float(v),2) for k,v in i.items()}); print('  ',' '.join(f"{r['i']}:{r['visto']}/{r['inc05']}" for r in q['res']))
