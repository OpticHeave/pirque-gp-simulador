"""Trazada de persona con la mirada dentro del cálculo: a la vez que el camino se busca hacia dónde apunta el morro, para que el paso siguiente quede en el centro de la imagen y el horizonte, lo menos tumbado posible.
uso: linea_mira.py pista@escala partida.json salida.json [clave=valor…]   (partida: una salida de linea_persona.py)"""
import sys
sys.path.insert(0,'/home/claude/sim/env')
from linea_persona import *
import mirada, vista
KQ=4
OM=dict(cam=22.,wbal=2.0,wver=1.6,wgiro=.10,wacel=.006,vis=1.7,girom=4.2,wt=1.,desl=62.,cielo=14.,wcielo=3.,wcerca=1.5,rs=22.,wapr=1.5)
class Mira(Persona):
    def __init__(s,pid,o):
        super().__init__(pid,o); K=s.K; M=s.M; n=M*KQ; s.nq=n
        # base cúbica periódica (B-spline) de los nudos de rumbo a las muestras
        B=np.zeros((M*K,n)); 
        for m in range(M):
            for k in range(K):
                x=m*KQ+s.t[k]*KQ; i=int(np.floor(x)); u=x-i
                for d,b in enumerate(((1-u)**3/6,(3*u**3-6*u*u+4)/6,(-3*u**3+3*u*u+3*u+1)/6,u**3/6)): B[m*K+k,(i+d-1)%n]+=b
        s.BQ=jnp.asarray(B); s.cc,s.ss=math.cos(math.radians(o['cam'])),math.sin(math.radians(o['cam'])); s.f=jax.jit(jax.value_and_grad(s.coste))
    # el rumbo se guarda como coseno y seno de una base (la de partida) más un desvío: así no hay que llevar la cuenta de las vueltas
    def rumbo(s,x): return s.base+(s.BQ@x[9*s.M:9*s.M+s.nq])
    def coste(s,x,w):
        o=s.o; c=super().coste(x[:9*s.M],w)-0.; T,p,V,A,oo,j0,j1=s.muestras(x[:9*s.M]); R=lambda q:jnp.maximum(q,0.)**2; P,v,a,j=oo; K=s.K; dt=jnp.repeat(T/K,K); q=P.reshape(-1,3); ve=v.reshape(-1,3); ac=a.reshape(-1,3); sp=jnp.sqrt((ve**2).sum(1)+1e-6)
        f=ac+jnp.array([0,0,9.794])+s.kd*sp[:,None]*ve; z=f/jnp.sqrt((f**2).sum(1,keepdims=True)+1e-6); ps=s.rumbo(x); h=jnp.stack([jnp.cos(ps),jnp.sin(ps),0*ps],1); y=jnp.cross(z,h); y=y/jnp.sqrt((y**2).sum(1,keepdims=True)+1e-6); xb=jnp.cross(y,z); e=xb*s.cc+z*s.ss; u=z*s.cc-xb*s.ss; d=-y
        T1=jnp.roll(T,-1); T2=jnp.roll(T,-2); a1=jnp.asarray(np.roll(s.aux,-1)*1.); a2=jnp.asarray(np.roll(s.aux,-2)*1.)*a1; fa=(T[:,None]*(1-jnp.asarray(s.t))+(a1*T1+a2*T2)[:,None]).reshape(-1)   # tiempo que falta para el paso
        ro=jnp.arctan2(d[:,2],jnp.sqrt(u[:,2]**2+1e-6)*jnp.sign(u[:,2]+1e-9)); pic=jnp.repeat(jnp.asarray(s.pica),K); rs=math.radians(o['rs']); c+=o['wbal']*((ro**2/(1+ro**2/rs**2)+.12*ro**2)*(1-.6*pic)*(1+o['wapr']*jnp.clip((1.0-fa)/.3,0,1))*dt).sum()   # cuesta casi lo mismo un giro fuerte que uno a medias: sale girar corto y volar nivelado
        C=p[s.nx]; r=(C[:,None]-P).reshape(-1,3); D=jnp.sqrt((r**2).sum(1)+1e-6); co=(e*r).sum(1)/D
        W=(jnp.clip((o['vis']*1.6-fa)/(o['vis']*.6),.25,1)+o['wcerca']*jnp.clip((1.5-fa)/.4,0,1))*jnp.clip((fa-.12)/.2,0,1); th=2*(1-co); c+=o['wver']*(W*th/(1+th/1.6)*dt).sum()
        g=(jnp.roll(ps,-1)-ps); g=jnp.arctan2(jnp.sin(g),jnp.cos(g)); g=g/((dt+jnp.roll(dt,-1))/2); c+=o['wgiro']*((g/3.)**2*dt).sum()+(R(jnp.abs(g)/o['girom']-1)*dt).sum()*8; ga=(g-jnp.roll(g,1))/dt; c+=o['wacel']*((ga/3.)**2*dt).sum()
        # ni mirar al cielo (frenar echándose atrás) ni al suelo
        el=e[:,2]; c+=o['wcielo']*(R(el-math.sin(math.radians(o['cielo'])))*dt).sum()*10+o['wcielo']*(R(-.62-el)*(1-.8*pic)*dt).sum()*6
        # deslizamiento: volar muy de lado no lo hace nadie
        hv=jnp.sqrt(ve[:,0]**2+ve[:,1]**2+.3); cs=(ve[:,0]*h[:,0]+ve[:,1]*h[:,1])/hv; c+=(R(math.cos(math.radians(o['desl']))-cs)*(1-pic)*dt).sum()*12
        return c+(o['wt']-1)*T.sum()
    def parte(s,L0,x):
        """rumbo de partida, con mirada.py, en las muestras de este cálculo"""
        T=np.exp(x[:s.M]); L={'T':T.tolist(),'p':L0['p'],'v':L0['v'],'a':L0['a']}; pa=vista.Pasos(*(s.pid)); h,_=mirada.mira(L,pa,cam=math.radians(s.o['cam'])); t=np.arange(len(h))*mirada.DTR; ps=np.unwrap(np.arctan2(h[:,1],h[:,0])); tc=np.r_[0,np.cumsum(T)][:-1]; ts=(tc[:,None]+T[:,None]*s.t).ravel(); s.base=jnp.asarray(np.interp(ts,t,ps)); return ps
if __name__=='__main__':
    pid,ini,sal=sys.argv[1:4]; o=dict(O); o.update(OM); o.update({k:float(v) for k,v in (q.split('=') for q in sys.argv[4:] if '=' in q)}); L=Mira(pid,o); L.pid=(pid.split('@')[0],pid.split('@')[1]); J=json.load(open(ini)); x=L.de(J); 
    if 'lento' in o: x[:L.M]+=o['lento']
    L.parte(J,x); L.f=jax.jit(jax.value_and_grad(L.coste)); x=np.r_[x,np.zeros(L.nq)]
    for w,n in ((40,int(o['it']*.3)),(120,int(o['it']))): r=minimize(lambda y:tuple(np.asarray(k,float) for k in L.f(y,float(w))),x,jac=True,method='L-BFGS-B',options=dict(maxiter=n,maxcor=30)); x=r.x
    i=informe(L,x[:9*L.M]); print('coste',round(r.fun,2),r.nit,{k:round(float(v),2) for k,v in i.items()}); T,p,V,A=[np.asarray(q) for q in L.abre(x[:9*L.M])]
    # rumbo cada 20 ms
    tc=np.r_[0,np.cumsum(T)][:-1]; ts=(tc[:,None]+T[:,None]*L.t).ravel(); ps=np.unwrap(np.asarray(L.rumbo(x))); Tv=T.sum(); n=int(round(Tv/.02)); g=np.arange(n)*Tv/n; pe=round((ps[-1]-ps[0])/(2*np.pi))*2*np.pi; ps3=np.r_[ps-pe,ps,ps+pe]; t3=np.r_[ts-Tv,ts,ts+Tv]; ru=np.interp(g,t3,ps3)
    json.dump({'pista':pid.partition('@')[0],'T':np.round(T,5).tolist(),'p':np.round(p,4).tolist(),'v':np.round(V,4).tolist(),'a':np.round(A,3).tolist(),'rumbo':np.round(ru,4).tolist(),'cam':o['cam'],'info':{k:round(float(v),2) for k,v in i.items()}},open(sal,'w'))
