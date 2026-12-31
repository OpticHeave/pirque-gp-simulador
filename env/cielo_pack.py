"""Pasa los cielos a texturas: capa de nubes y montes en WebP (raíz de x/(1+x)) y base suave en medio float."""
import numpy as np, json, os, sys
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
P='/home/claude/sim/env/tmp/'; O='/home/claude/sim/assets/cielo/'; os.makedirs(O,exist_ok=True)
# color con el que se ve el cielo y color con el que alumbra. El nublado se ve mucho más oscuro que un cielo cubierto normal: es lo que enseña el DVR (cielo unas 5 veces más claro que el pasto)
# los soleados, contrastados con la foto con sol del PDF de entrenamientos: cielo casi tan claro como el pasto y tela blanca que sale blanca (balance de blancos de la cámara, tercer valor: lo que multiplica al sol)
TONO={'inv':([.63,.55,.66],[1.15,.95,1.],[.96,1,1.08]),'ver':([.68,.565,.625],[1.21,.95,.92],[.99,1,1.03]),'nub':([.34,.34,.345],[1,1,1]),'ata':([.52,.51,.52],[1.35,1.24,1.2],[.95,1.1,1.9],[.98,1.04,1.3])}
def calima(C,B,sig,tinte):
    """bruma extra sobre los montes según su distancia real (relieve): en la foto de julio salen grises y azulados, no verdes"""
    H,W=C.shape[:2]; D='/home/claude/sim/ref/dem/'; r=np.loadtxt(D+'polar_r.txt'); PH=np.fromfile(D+'polar_h.bin',np.float32).reshape(8192,900); el=np.maximum.accumulate(np.degrees(np.arctan2(PH-3,r[None])),1); e=94*(1-(np.arange(H)+.5)/H)**1.4-4; f10=int(np.abs(e-11).argmin()); bas=np.repeat(np.repeat(B[int(f10*B.shape[0]/H)][None],1,0),1,0)[0]
    cie=(C[f10,:,:3]+np.repeat(bas,W//B.shape[1],0)[:W]*(1-C[f10,:,3:])).mean(0); hz=cie*np.array(tinte); fil=np.where((e<12)&(e>-3.5))[0]
    for x in range(W):
        p=el[int((x+.5)/W*8192)]; k=np.searchsorted(p,e[fil]); m=k<900; T=np.exp(-sig*r[np.minimum(k,899)])[:,None]; ys=fil[m]; a=C[ys,x,3:]; q=np.clip((C[ys,x,:3]@[.2126,.7152,.0722]-.0026)/.0018,0,1)[:,None]; Tm=1-(1-T[m])*q; C[ys,x,:3]=C[ys,x,:3]*Tm+hz*(1-Tm)*a      # q: la arboleda cercana, casi negra, se queda como está
    return C
def one(n):
    J=json.load(open(P+n+'.json')); W,H=J['w'],J['h']; C=np.fromfile(P+n+'_c.bin','<f4').reshape(H,W,4); B=np.fromfile(P+n+'_b.bin','<f4').reshape(J['bh'],J['bw'],3)
    if n=='nub': C=calima(C,B,3.2e-5,(.95,1.,1.20))
    if len(TONO[n])>2:      # montes y nubes llevan el color de la luz del sol, no el del cielo; y los montes, además, el brillo que tienen en la foto
        e=94*(1-(np.arange(H)+.5)/H)**1.4-4; k=np.clip((e-9)/5,0,1)[:,None]   # al atardecer la cámara compensa parte del naranja (balance de blancos); en las nubes, menos (cuarto trío)
        C[...,:3]*=(np.array(TONO[n][3] if len(TONO[n])>3 else TONO[n][2])*.80/np.array(TONO[n][0])*(k+(1-k)*np.array([.50,.47,.36])))[:,None].astype(np.float32)
    Lm=float(max(.06,2.2*np.mean(B[20:100]))); x=np.maximum(C[...,:3],0); e=np.sqrt(x/(x+Lm)); im=np.round(np.dstack([e,np.clip(C[...,3],0,1)])*255).astype(np.uint8); Image.fromarray(im[...,:3]).save(O+n+'_c.webp',quality=93,method=5); Image.fromarray(im[...,3]).save(O+n+'_a.webp',quality=90,method=5); hz=int(J['bh']*.895)
    if n=='nub': B[:hz]=B[:hz]*.9+np.array([.050,.054,.062])   # por los huecos entre nubes se ve cielo claro, no gris oscuro
    b=np.dstack([B,np.ones(B.shape[:2])]).astype(np.float16); open(O+n+'_b.bin','wb').write(b.tobytes()); J['lm']=Lm; T=TONO[n]; J['tono'],J['tonoL']=T[:2]; J['esol']=[v*(T[2][k] if len(T)>2 else 1) for k,v in enumerate(J['esol'])]; json.dump(J,open(O+n+'.json','w'),separators=(',',':')); return n,Lm,[os.path.getsize(O+n+s)//1024 for s in('_c.webp','_a.webp','_b.bin')]
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(one,sys.argv[1:] or ('inv','ver','nub','ata')): print(*r)
