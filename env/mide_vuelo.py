"""Mide un vuelo real de vuela_persona.cjs con los criterios de vista.py: horizonte, paso siguiente a la vista, de frente al cruzar. uso: mide_vuelo.py vuelo.json [cam]"""
import sys,json,math; sys.path.insert(0,'/home/claude/sim/env')
import numpy as np, vista
def R_de(q): x,y,z,w=q.T; return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
def mide(f,cam=None,fh=72,ver=True):
    V=json.load(open(f)); cam=V['cam'] if cam is None else cam; F=np.array(V['F']); t=F[:,0]; p=F[:,1:4]; R=R_de(F[:,7:11]); a=math.radians(cam); e=R[:,:,0]*math.cos(a)+R[:,:,2]*math.sin(a); u=R[:,:,2]*math.cos(a)-R[:,:,0]*math.sin(a); d=-R[:,:,1]
    ro=np.degrees(np.abs(np.arctan2(d[:,2],u[:,2]))); el=np.degrees(np.arcsin(e[:,2])); pa=vista.Pasos(); X=V['cruces']; Nn=pa.norm(); T=[V['t0']]+list(np.cumsum(V['tiempos'])+V['t0']); out=[]; tx=np.array([x[0] for x in X]); sg=np.array([x[1] for x in X]); C=np.array([x[2:5] for x in X])
    k=np.searchsorted(tx,t,side='right'); k2=np.minimum(k,len(tx)-1); r=C[k2]-p; D=np.linalg.norm(r,axis=1)+1e-6; ang=lambda v: np.degrees(np.arccos(np.clip(v,-1,1))); xx=(r*d).sum(1); yy=(r*u).sum(1); zz=(r*e).sum(1); h=np.hypot(xx,yy)+1e-9; th=np.arctan2(h,zz); kk=np.tan(.5*th); tx_=math.tan(.5*math.radians(fh)); ty_=tx_*9/16; sx=xx/h*kk/tx_; sy=yy/h*kk/ty_; vis=(np.abs(sx)<1)&(np.abs(sy)<1)&(zz>-.2*D)
    for v in range(len(T)-1):
        m=(t>=T[v])&(t<T[v+1]); vs=[]; fr=[]
        for i in range(len(tx)):
            if not (T[v]<tx[i]<=T[v+1]+1e-6): continue
            j=np.searchsorted(t,tx[i]-.06); n=0
            while j-n>=0 and vis[j-n] and (k2[j-n]==i): n+=1
            vs.append(n*(t[1]-t[0])+.06 if n else 0.); q=np.searchsorted(t,tx[i]-.5); w=C[i]-p[q]; w/=np.linalg.norm(w)+1e-9; fr.append(float(np.degrees(np.arccos(np.clip(w@Nn[sg[i]],-1,1)))))
        q=dict(vuelta=round(T[v+1]-T[v],2),hor_med=np.median(ro[m]),hor_p90=np.percentile(ro[m],90),hor45=100*(ro[m]>45).mean(),vis=100*vis[m].mean(),cielo30=100*(el[m]>30).mean(),cielo40=100*(el[m]>40).mean(),antes=np.median(vs),cortos=int(np.sum(np.array(vs)<.5)),frente=np.median(fr)); out.append(q)
        if ver: print(f.split('/')[-1],'cám',cam,'v',v+1,' '.join(f'{a}={b:.1f}' if isinstance(b,float) else f'{a}={b}' for a,b in q.items()))
    return out,dict(t=t,p=p,R=R,ro=ro,el=el,vis=vis,k=k2,sg=sg,tx=tx,T=T)
if __name__=='__main__': mide(sys.argv[1],float(sys.argv[2]) if len(sys.argv)>2 else None)
