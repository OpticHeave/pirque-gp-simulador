"""Añade a una trazada de linea_mira.py la salida desde la parrilla y el rumbo del morro en ese tramo. uso: salida_persona.py pista@escala linea.json salida.json [E]"""
import sys; sys.path.insert(0,'/home/claude/sim/env')
from linea_persona import *
import vista
pid,ini,sal=sys.argv[1:4]; E=int(sys.argv[4]) if len(sys.argv)>4 else 3; J=json.load(open(ini)); o=dict(O); o.update(fmax=22.,vmax=11.,wmax=6.,omax=4.,ancho=1.6); L=Persona(pid,o); L.vmin=4.; x=L.de(J); L.anda=0.; c,s=L.salida(x,E=E,it=500); J['salida']=s
# rumbo: de la parrilla (sin mover el morro hasta despegar) al de la vuelta, mirando al siguiente paso
T=np.array(s['T']); p,v,a=[np.array(s[k]) for k in 'pva']; q=[np.r_[p[1:],[np.array(J['p'][E])]],np.r_[v[1:],[np.array(J['v'][E])]],np.r_[a[1:],[np.array(J['a'][E])]]]; tc=np.r_[0,np.cumsum(T)]; n=int(round(tc[-1]/.02)); t=np.arange(n+1)*tc[-1]/n; P=np.zeros((n+1,3)); V=P.copy(); A=P.copy(); i=np.clip(np.searchsorted(tc,t,side='right')-1,0,len(T)-1)
for k in range(len(T)): m=i==k; P[m],V[m],A[m]=vista.hermite(p[k],v[k],a[k],q[0][k],q[1][k],q[2][k],T[k],(t[m]-tc[k])/T[k])
r=np.array(J['rumbo']); TV=sum(J['T']); tE=sum(J['T'][:E]); d=TV/len(r); f=lambda tt: np.interp(tt/d,np.arange(len(r)),r)
par=next(o for o in L.T['objetos'] if o['k']=='parrilla'); y0=par['yaw']; G=L.T['puertas']; C=np.array([J['p'][k] for k in range(len(G))]); nx=[k for k in range(E+1) if not G[k].get('aux')]; X={k:tc[k+len(T)-E] for k in range(E)}
az=np.zeros(n+1); w=np.zeros(n+1)
for j,tt in enumerate(t):
    k=next((k for k in nx if k<E and X[k]>tt+.12),None); c=C[k] if k is not None else C[next(k for k in range(E,len(G)) if not G[k].get('aux'))]; az[j]=math.atan2(c[1]-P[j,1],c[0]-P[j,0]); w[j]=1.
az=np.unwrap(np.r_[y0,az])[1:]; yE=f(tE); az+=0; yE=yE+2*np.pi*round((az[-1]-yE)/(2*np.pi)); dE=(f(tE+.02)-f(tE-.02))/.04
from scipy.optimize import lsq_linear
# mínimos cuadrados: mirar al paso, giros suaves, principio y final fijados
D1=np.eye(n+1,k=1)[:-1]-np.eye(n+1)[:-1]; D2=D1[1:,:]*0; D2=np.eye(n-1,n+1,k=2)-2*np.eye(n-1,n+1,k=1)+np.eye(n-1,n+1); M=np.r_[np.diag(w)*.35,D1/.02*.05,D2/.0004*.012]; b=np.r_[az*w*.35,np.zeros(n+n-1)]; F=1e3; I=np.eye(n+1); M=np.r_[M,F*I[:16],F*I[-1:],F*.02*(I[-1:]-I[-2:-1])/.02*1]; b=np.r_[b,np.full(16,F*y0),F*yE,F*.02*dE]; ps=np.linalg.lstsq(M,b,rcond=None)[0]
J['salida']['rumbo']=np.round(ps-2*np.pi*round((yE-f(tE))/(2*np.pi)),4).tolist(); json.dump(J,open(sal,'w')); print('salida coste',round(float(c[0]) if np.ndim(c) else float(c),2),'T',round(tc[-1],2),'giro máx',round(np.degrees(np.abs(np.diff(ps))).max()/.02),'v máx',round(np.linalg.norm(V,axis=1).max(),1),'z',np.round(P[::max(1,n//8),2],1).tolist())
