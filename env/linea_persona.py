"""Trazada «de persona»: no busca el tiempo mínimo, sino que se vea bien. Encara cada paso de frente, por el centro, con poco balanceo y a un ritmo tranquilo.
Parte de una trazada de linea.py y usa sus mismos límites de choque. uso: linea_persona.py pista@escala partida.json salida.json [clave=valor…]"""
import sys,json,math,numpy as np
sys.path.insert(0,'/home/claude/sim/env')
from linea import *
O=dict(fmax=17.,wmax=4.5,vmax=11.5,lado=46.,cara=24.,wcara=60.,wlado=26.,tau=.60,umax=.14,ancho=1.6,it=500,jerk=1.,vmin=4.6,cruce=.965,omax=3.0,bpen=1.,sube=.55,fmin=7.,wfmin=40.,freno=13.,wfreno=60.,globo=.35,wglobo=25.,wcruce=4.)
class Persona(Linea):
    def __init__(s,pid,o):
        s.o=o; super().__init__(pid,o['fmax'],o['wmax'],.12,o['vmax']); s.vmin=o['vmin']; s.omax=o['omax']; G=s.T['puertas']; M=s.M; aux=np.array([bool(g.get('aux')) for g in G]); inc=np.array([bool(g['inc']) for g in G]); v=np.array([g['k']!='h' for g in G]); s.aux=aux
        s.um=np.where(v,o['umax'],s.um); z0,z1=s.z0.copy(),s.z1.copy()
        for i,g in enumerate(G):
            if g['k']!='h': c=(g['i0']+g['ih'])/2+(.05 if not g['i0'] else 0); z0[i],z1[i]=c-.13,c+.13
            elif not aux[i]: z0[i],z1[i]=(.75,1.35) if g['z']>0 else (1.05,1.9)      # junto a una bandera, a la altura de siempre; por encima de una puerta, un metro escaso
            elif aux[i]: s.um[i]=max(s.um[i],o['ancho']); z0[i]=max(.9,z0[i]-.4); z1[i]=z1[i]+.6
        # los puntos de ayuda (las vueltas entre pasos) no suben mucho más que el más alto de sus dos pasos; si lo que viene es picar dentro de un cubo o de la torre, sí
        za=np.array([g['z'] for g in G])+(z0+z1)/2; re=np.where(~aux)[0]
        for i in np.where(aux)[0]:
            a=next(k%M for k in range(i-1,i-M,-1) if not aux[k%M]); b=next(k%M for k in range(i+1,i+M) if not aux[k%M])
            if not inc[b]: z1[i]=min(z1[i],max(za[a],za[b])+o['sube']); z0[i]=min(max(z0[i],min(za[a],za[b])-.35),z1[i]-.3)
        s.z0,s.z1=z0,z1; s.vm=np.where(inc,2.6,np.where(aux,1.2,3.6)); s.cosm=np.where(v&~inc,o['cruce'],np.where(inc,.86,np.where(aux,.2,.80)))
        # siguiente paso de verdad al que lleva cada tramo, y si entre medias hay puntos de ayuda
        s.nx=np.array([next((m+k)%M for k in range(1,M) if not aux[(m+k)%M]) for m in range(M)]); s.v=v; s.inc=inc; s.f=jax.jit(jax.value_and_grad(s.coste))
        # en los pasos que miran hacia abajo (cubos y torre negra) se pica: ahí no se limita el cabeceo
        s.pica=np.array([1. if inc[(m+1)%M] or inc[m] else 0. for m in range(M)])
    def coste(s,x,w):
        o=s.o; T,p,V,A,oo,j0,j1=s.muestras(x); c=s.limites(T,oo,w); R=lambda q:jnp.maximum(q,0.)**2; P,v,a,j=oo; dt=(T/s.K)[:,None]
        vn=(V*s.n).sum(1)/jnp.sqrt((V**2).sum(1)+1e-3); c+=(R(s.cosm-vn)/(1-s.cosm+.02)).sum()*o['wcruce']; c+=(R(1-(V*s.n).sum(1)/s.vm)).sum()*20; c+=o['jerk']*1e-4*((jnp.roll(j1,1,0)-j0)**2).sum()/s.M
        sp=jnp.sqrt((v**2).sum(-1)+1e-6); f=a+jnp.array([0,0,9.794])+s.kd*sp[...,None]*v; F=jnp.sqrt((f**2).sum(-1)+1e-6); h=f/F[...,None]
        # balanceo: lo que se inclina el dron hacia los lados de su marcha (el cabeceo no tumba el horizonte)
        hv=jnp.sqrt(v[...,0]**2+v[...,1]**2+.6); la=(h[...,0]*v[...,1]-h[...,1]*v[...,0])/hv; c+=(R(jnp.abs(la)-math.sin(math.radians(o['lado'])))*dt).sum()*o['wlado']*10
        ca=(h[...,0]*v[...,0]+h[...,1]*v[...,1])/hv; c+=(R(jnp.abs(ca)-.62)*dt).sum()*30*1.; c+=(R(-ca-math.sin(math.radians(o['freno'])))*dt).sum()*o['wfreno']   # frenar sin echarse atrás, que la cámara se va al cielo
        c+=(R(1-F/o['fmin'])*(1-jnp.asarray(s.pica)[:,None])*dt).sum()*o['wfmin']      # ni quedarse sin gas en lo alto: el dron flota, se tumba y pierde la vista
        # nada de globos: entre dos pasos no se sube mucho más que el más alto de los dos
        zc=jnp.maximum(p[:,2],jnp.roll(p[:,2],-1))+o['globo']; c+=(R(P[...,2]-zc[:,None])*dt).sum()*o['wglobo']
        # encarar: en el último medio segundo largo, la línea que va del dron al centro del hueco casi coincide con el eje del paso
        C=p[s.nx]; n=jnp.asarray(s.n)[s.nx]; r=C[:,None]-P; d=jnp.sqrt((r**2).sum(-1)+1e-6); co=(r*n[:,None]).sum(-1)/d
        # tiempo que falta para el siguiente paso de verdad (hasta dos puntos de ayuda por medio)
        T1=jnp.roll(T,-1); T2=jnp.roll(T,-2); a1=jnp.asarray(np.roll(s.aux,-1)*1.); a2=jnp.asarray(np.roll(s.aux,-2)*1.)*a1; ex=a1*T1+a2*T2; t=jnp.asarray(s.t); ta=T[:,None]*(1-t)+ex[:,None]
        W=jnp.clip((o['tau']*1.35-ta)/(o['tau']*.35),0,1)*jnp.clip((d-.45)/.3,0,1); k=jnp.asarray(np.where(s.v[s.nx],1.,.35)*np.where(s.inc[s.nx],.4,1.)); lim=math.cos(math.radians(o['cara'])); c+=(R(lim-co)*W*k[:,None]*dt).sum()*o['wcara']
        return T.sum()+c
if __name__=='__main__':
    pid,ini,sal=sys.argv[1:4]; o=dict(O); o.update({k:float(v) for k,v in (q.split('=') for q in sys.argv[4:] if '=' in q)}); L=Persona(pid,o); J=json.load(open(ini)); J=J if 'T' in J else J[0]; x=L.de(J)
    x[:L.M]+=.12
    for w,n in ((20,int(o['it']*.4)),(120,int(o['it']))): r=minimize(lambda y:tuple(np.asarray(k,float) for k in L.f(y,float(w))),x,jac=True,method='L-BFGS-B',options=dict(maxiter=n,maxcor=30)); x=r.x
    i=informe(L,x); print('coste',round(r.fun,2),r.nit,{k:round(float(v),2) for k,v in i.items()}); T,p,V,A=[np.asarray(q) for q in L.abre(x)]
    json.dump({'pista':pid.partition('@')[0],'T':np.round(T,5).tolist(),'p':np.round(p,4).tolist(),'v':np.round(V,4).tolist(),'a':np.round(A,3).tolist(),'info':{k:round(float(v),2) for k,v in i.items()}},open(sal,'w'))
