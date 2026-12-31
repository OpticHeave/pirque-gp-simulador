"""Relieve real alrededor de la pista (teselas públicas 'terrarium' de elevation-tiles-prod): malla polar de alturas para el horizonte."""
import numpy as np, math, os, urllib.request, io
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
LAT,LON=-33.62305,-70.5606; D='/home/claude/sim/ref/dem/'; R=6371000.
def tile(z,x,y):
    f=D+f'{z}_{x}_{y}.png'
    if not os.path.exists(f): b=urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png',timeout=60).read(); open(f,'wb').write(b)
    a=np.asarray(Image.open(f).convert('RGB')).astype(np.float32); return a[...,0]*256+a[...,1]+a[...,2]/256-32768
def mosaic(z,rad):
    n=2**z; X=(LON+180)/360*n; Y=(1-math.log(math.tan(math.radians(LAT))+1/math.cos(math.radians(LAT)))/math.pi)/2*n; w=2*math.pi*6378137*math.cos(math.radians(LAT))/n; k=int(math.ceil(rad/w)); x0,y0=int(X)-k,int(Y)-k; m=2*k+1
    with ThreadPoolExecutor(8) as ex: T=list(ex.map(lambda q:tile(z,x0+q%m,y0+q//m),range(m*m)))
    A=np.concatenate([np.concatenate(T[i*m:(i+1)*m],1) for i in range(m)]); return A,(X-x0)*256,(Y-y0)*256,w/256
def sample(M,e,n):
    A,cx,cy,s=M; u=np.clip(cx+e/s-.5,0,A.shape[1]-1.001); v=np.clip(cy-n/s-.5,0,A.shape[0]-1.001); i,j=v.astype(int),u.astype(int); a,b=v-i,u-j; return A[i,j]*(1-a)*(1-b)+A[i,j+1]*(1-a)*b+A[i+1,j]*a*(1-b)+A[i+1,j+1]*a*b
if __name__=='__main__':
    Ms=[(12,16000.),(10,115000.)]; M=[mosaic(z,r) for z,r in Ms]; print([m[0].shape for m in M]); z0=float(sample(M[0],np.array([0.]),np.array([0.]))[0]); print('cota',z0)
    na,nr=8192,900; az=(np.arange(na)+.5)/na*2*np.pi; r=350*(115000/350)**(np.arange(nr)/(nr-1)); E,Nn=np.sin(az)[:,None]*r[None],np.cos(az)[:,None]*r[None]
    h=np.where(r[None]<14000,sample(M[0],E,Nn),sample(M[1],E,Nn)); t=np.clip((r-11000)/3000,0,1)[None]; h=sample(M[0],np.clip(E,-15000,15000),np.clip(Nn,-15000,15000))*(1-t)+sample(M[1],E,Nn)*t
    # caída por curvatura y refracción
    H=h-z0-(r[None]**2)/(2*R*1.16); el=np.degrees(np.arctan2(H-3,r[None])); mx=el.max(1); print('elevación máx. por azimut (cada 15°):',np.round([mx[int(a/360*na)] for a in range(0,360,15)],1)); H.astype(np.float32).tofile(D+'polar_h.bin'); h.astype(np.float32).tofile(D+'polar_z.bin'); np.savetxt(D+'polar_r.txt',r); print(na,nr)
