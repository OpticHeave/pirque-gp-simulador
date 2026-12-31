"""Qué se ve desde el dron a lo largo de una trazada: balanceo del horizonte, a qué distancia y con cuánto tiempo aparece cada paso y con qué ángulo se encara.
Trabaja con la postura nominal (la que piden la aceleración y la resistencia); el vuelo de verdad se comprueba luego en el núcleo."""
import json,math,numpy as np
S='/home/claude/sim/'; G=9.794
def geo(pid='xibalba',e='0.78'): return json.load(open(f'{S}env/geo/{pid}_{e}.json'))
def hermite(p,v,a,q,w,b,T,s):
    s=s[:,None]; s2,s3,s4,s5=s*s,s**3,s**4,s**5
    f=[1-10*s3+15*s4-6*s5,s-6*s3+8*s4-3*s5,.5*s2-1.5*s3+1.5*s4-.5*s5,10*s3-15*s4+6*s5,-4*s3+7*s4-3*s5,.5*s3-s4+.5*s5]
    d=[-30*s2+60*s3-30*s4,1-18*s2+32*s3-15*s4,s-4.5*s2+6*s3-2.5*s4,30*s2-60*s3+30*s4,-12*s2+28*s3-15*s4,1.5*s2-4*s3+2.5*s4]
    g=[-60*s+180*s2-120*s3,-36*s+96*s2-60*s3,1-9*s+18*s2-10*s3,60*s-180*s2+120*s3,-24*s+84*s2-60*s3,3*s-12*s2+10*s3]
    C=[p,v*T,a*T*T,q,w*T,b*T*T]; e=lambda F,n: sum(c[None]*x for c,x in zip(C,F))/T**n; return e(f,0),e(d,1),e(g,2)
def vuelta(L,dt=.01):
    """muestras de una vuelta desde el paso 0: t, p, v, a, instantes de cruce"""
    T=np.array(L['T']); p,v,a=[np.array(L[k]) for k in 'pva']; M=len(T); tc=np.r_[0,np.cumsum(T)]; t=np.arange(0,tc[-1],dt); i=np.clip(np.searchsorted(tc,t,side='right')-1,0,M-1); P=np.zeros((len(t),3)); V=P.copy(); A=P.copy()
    for k in range(M):
        m=i==k
        if m.any(): j=(k+1)%M; P[m],V[m],A[m]=hermite(p[k],v[k],a[k],p[j],v[j],a[j],T[k],(t[m]-tc[k])/T[k])
    return t,P,V,A,tc
def postura(V,A,h,m=.495,cda=(.0052,.0070,.0104),kl=.12):
    c=.565/m; f=A+[0,0,G]; 
    def base(f):
        z=f/np.linalg.norm(f,axis=1,keepdims=True); y=np.cross(z,np.c_[h,0*h[:,0]]); y/=np.maximum(np.linalg.norm(y,axis=1,keepdims=True),1e-6); return np.stack([np.cross(y,z),y,z],2)
    R=base(f)
    for _ in range(2): b=np.einsum('nji,nj->ni',R,V); k=c*(np.abs(b)*cda).sum(1)+kl; f=A+[0,0,G]+k[:,None]*V; R=base(f)
    return R,f
def camara(R,cam):
    c,s=math.cos(cam),math.sin(cam); return R[:,:,0]*c+R[:,:,2]*s, -R[:,:,1], R[:,:,2]*c-R[:,:,0]*s     # eje, derecha, arriba
def rumbo_robot(L,t,P,tc,ad=.42):
    n=int(round(ad/(t[1]-t[0]))); d=np.roll(P,-n,0)-P; h=d[:,:2]; return h/np.maximum(np.linalg.norm(h,axis=1,keepdims=True),1e-6)
class Pasos:
    def __init__(s,pid='xibalba',e='0.78'):
        s.T=geo(pid,e); s.g=s.T['puertas']; s.M=len(s.g); s.aux=np.array([bool(g.get('aux')) for g in s.g]); s.i=np.where(~s.aux)[0]      # índice de tramo de cada paso de verdad
        s.nom=[t['t'] for t in [x for x in json.load(open(S+'assets/pistas.json')) if x['id']==pid][0]['puertas']]
    def centro(s,L):
        """centro del hueco de cada paso (en banderas y pasos por encima, por donde pasa la trazada)"""
        o=[]
        for k in s.i:
            g=s.g[k]; o.append(np.array(L['p'][k]) if g['k']=='h' else np.array([g['x'],g['y'],g['z']])+np.array(g['m'])*(g['i0']+g['ih'])/2)
        return np.array(o)
    def norm(s): return np.array([s.g[k]['n'] for k in s.i],float)
def analiza(L,pasos,h=None,cam=math.radians(42),dt=.01,fh=72.,asp=16/9,lente=None):
    t,P,V,A,tc=vuelta(L,dt); h=rumbo_robot(L,t,P,tc) if h is None else h; R,f=postura(V,A,h); e,d,u=camara(R,cam); C=pasos.centro(L); N=pasos.norm(); X=tc[:-1][pasos.i]; n=len(C); Tv=tc[-1]
    roll=np.degrees(np.arctan2(d[:,2],u[:,2])); lad=np.degrees(np.arccos(np.clip(R[:,2,2],-1,1))); el=np.degrees(np.arcsin(np.clip(e[:,2],-1,1)))
    # siguiente paso en cada instante
    sig=np.searchsorted(X,t,side='right')%n; r=C[sig]-P; D=np.linalg.norm(r,axis=1); r/=np.maximum(D,1e-6)[:,None]; x,y,z=(r*d).sum(1),(r*u).sum(1),(r*e).sum(1); th=np.arctan2(np.hypot(x,y),z); hh=np.maximum(np.hypot(x,y),1e-6); LK=.5; k=np.tan(LK*th); tx=math.tan(LK*math.radians(fh)); sx,sy=x/hh*k/tx,y/hh*k/(tx/asp)
    falta=(X[sig]-t)%Tv; ok=(np.abs(sx)<.75)&(np.abs(sy)<.80)&(z>0); inc=np.degrees(np.arccos(np.clip((r*N[sig]).sum(1),-1,1))); va=V/np.linalg.norm(V,axis=1,keepdims=True)
    res=[]
    for i in range(n):
        m=(sig==i); fa=falta[m]; o=np.argsort(fa); fa,okk,sxx,syy,ii=fa[o],ok[m][o],sx[m][o],sy[m][o],inc[m][o]; q=fa>.25      # los últimos 0,25 s no cuentan: el hueco ya se sale por los bordes
        w=np.where(q&~okk)[0]; ini=fa[q&okk].min() if (q&okk).any() else 9; vis=0
        if (q&okk).any(): a=np.where(q&okk)[0][0]; b=a
        if (q&okk).any():
            while b+1<len(fa) and okk[b+1]: b+=1
            vis=fa[b]
        j=min(len(ii)-1,int(np.searchsorted(fa,.5))); kc=int(round(X[i]/dt))%len(t); res.append(dict(i=i,visto=round(float(vis),2),desde=round(float(ini),2),inc05=round(float(ii[j])),cruce=round(float(np.degrees(np.arccos(np.clip(va[kc]@N[i],-1,1))))),v=round(float(np.linalg.norm(V[kc])),1),tramo=round(float(fa.max()),2)))
    return dict(t=t,P=P,V=V,A=A,R=R,roll=roll,lad=lad,el=el,sig=sig,falta=falta,sx=sx,sy=sy,ok=ok,D=D,res=res,X=X,Tv=Tv,f=f,h=h)
def resumen(q,nom=''):
    a=np.abs(q['roll']); v=np.linalg.norm(q['V'],axis=1); vis=np.array([r['visto'] for r in q['res']]); inc=np.array([r['inc05'] for r in q['res']]); cr=np.array([r['cruce'] for r in q['res']])
    print(f"{nom}: vuelta {q['Tv']:.1f} s, v media {v.mean():.1f} máx {v.max():.1f} m/s | horizonte: mediana {np.median(a):.0f}°, p90 {np.percentile(a,90):.0f}°, >45° {100*(a>45).mean():.0f} %, >60° {100*(a>60).mean():.0f} % | paso siguiente a la vista {100*q['ok'].mean():.0f} % del tiempo; visto antes de cruzar: mediana {np.median(vis):.2f} s, menos de 0,5 s en {(vis<.5).sum()} | encarado a 0,5 s: mediana {np.median(inc):.0f}°, >35° en {(inc>35).sum()} | cruce mediana {np.median(cr):.0f}°, máx {cr.max()}°")
if __name__=='__main__':
    pa=Pasos(); LS=json.load(open(S+'assets/lineas.json'))
    for n,c in (('f',42),('m',42),('l',42),('l',30)):
        L=[l for l in LS if l['pista']=='xibalba' and l['nivel']==n][0]; q=analiza(L,pa,cam=math.radians(c)); resumen(q,f'{n} cám {c}°')
