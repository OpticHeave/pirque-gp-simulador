// Pista: geometría de puertas, banderas, conos y parrilla, sus obstáculos para la física y la lógica de paso
'use strict';
const AZUL=[.045,.26,.58],NARANJA=[.80,.13,.02],NEGRO=[.02,.02,.022],BLANCO=[.78,.77,.74];
const ESTILO=[{f:0,b:3,m:0,mb:3},{f:1,b:4,m:1,mb:4},{f:2,b:2,m:2,mb:2},{f:5,b:5,m:5,mb:5}];   // filas del impreso de travesaños y columnas de mangas (anverso y reverso)
function azar(s){ let a=(s*2654435761)>>>0||1; return ()=>{ a^=a<<13;a>>>=0;a^=a>>>17;a^=a<<5;a>>>=0; return a/4294967296; }; }
// moqueta de salida con las flechas naranjas
function parrilla(M,px,py,yaw,e=.35){ const f=[Math.cos(yaw),Math.sin(yaw),0],l=[-f[1],f[0],0],z=[0,0,1]; M.caja([px,py,.0075],f,l,z,[.70,1.75,.0085],MAT.moqueta,[.030,.030,.032],.5,e); for(let k=0;k<4;k++){ const y=-1.30+k*.8667; for(let c=0;c<3;c++) for(const s of [1,-1]){ const cx=-.42+c*.30; M.sup(e<.1?5:1,e<.1?3:1,(a,b)=>{ const t=a,u=cx+.17*(1-t)+b*.10-.10,v=y+s*t*.24; return [px+f[0]*u+l[0]*v,py+f[1]*u+l[1]*v,.0172,a,b]; },MAT.moqueta,NARANJA.map(v=>v*.8),s>0); } } }
// Banderas medidas en la foto del 26 de julio y en el DVR, en metros reales desde lo alto de la puerta: la de Killstore es una gota (mástil que
// se dobla por encima y tela que acaba en punta) y las blancas, plumas (ancho casi constante y punta arriba)
const GOTA={pie:.56,m:[[0,0],[.014,.224],[.037,.469],[.062,.694],[.106,.892],[.164,1.052],[.237,1.175],[.332,1.280],[.443,1.343],[.548,1.361],[.660,1.345]],punta:[[.735,1.32],[.796,1.286]],f:[[0,0],[.097,.144],[.212,.377],[.312,.541],[.432,.726],[.541,.910],[.619,1.081],[.708,1.205],[.678,1.330]],w:.84,h:1.40};
const PLUMA={pie:.12,h:2.05,w:.62,m:z=>.58*Math.pow(Math.max(0,(z/2.05-.45)/.55),2.6),f:z=>.42+.16*z/2.05};
const TELA=.30, TELA_B=.15;   // kg/m² de las telas: la malla de PVC de las puertas (la de Gemfan de 5 pies pesa 620 g entera) y el poliéster de las banderas
const GRANDE=1.42/4.788;   // las puertas de Velocidrone son 1,42 veces las reales y sus banderas miden 4,788 m
// Puertas de Pirque: tubos de 2 m, de los que hay que descontar las telas (30 cm de manga a cada lado y 30 de travesaño, medidos en la foto del 26 de
// julio): quedan libres 1,40 m de ancho y 1,70 de alto. Las demás medidas van en proporción a la puerta de Velocidrone, de 3,20 × 2,56 m
const REAL=.78,anchoDe=e=>e===REAL?.625:e;
// Dónde queda una bandera: si va sobre una puerta, en su esquina y en proporción a ella; si no, clavada en el suelo
function pieBandera(T,o,esc,ew){ let g=null; for(const p of T.puertas) if(p.k==='p'&&o.z>p.z+.2&&o.z<p.z+p.h+.4&&Math.hypot(p.x-o.x,p.y-o.y)<p.w+.7) g=p; if(!g) return {x:o.x,y:o.y,z:o.z,zt:.5,k:o.h*esc/2.85,g}; const z=o.z*esc; return {x:g.x+(o.x-g.x)*ew,y:g.y+(o.y-g.y)*ew,z,zt:Math.max(0,(g.z+g.h)*esc-z),k:o.h*GRANDE*esc,g}; }
// Las zonas de paso son de aire, pero acompañan a lo que las limita: las que empiezan por encima de una puerta bajan con ella, y el borde que toca una
// bandera se mueve con la bandera, para que rodearla por el lado malo no cuente
function zona(T,g,n,l,esc,ew){
  let a=-g.w,b=g.w; if(g.k==='h') for(const o of T.objetos){ if(o.k!=='bandera') continue; const f=pieBandera(T,o,esc,ew); if(!f.g) continue; const u=(o.x-g.x)*l[0]+(o.y-g.y)*l[1],d=(o.x-g.x)*n[0]+(o.y-g.y)*n[1],m=(f.x-o.x)*l[0]+(f.y-o.y)*l[1]; if(Math.abs(d)>2||Math.abs(Math.abs(u)-g.w)>.9) continue; if(u>0) b+=m; else a+=m; }
  const c=(a+b)/2; return {x:g.x+l[0]*c,y:g.y+l[1]*c,z:g.z>1?g.z*esc:g.z,w:(b-a)/2};
}
function porArco(P){ const L=[0]; for(let i=1;i<P.length;i++) L.push(L[i-1]+Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1])); const n=L[L.length-1]; return t=>{ const s=t*n; let i=1; while(i<P.length-1&&L[i]<s) i++; const k=(s-L[i-1])/(L[i]-L[i-1]); return [P[i-1][0]+(P[i][0]-P[i-1][0])*k,P[i-1][1]+(P[i][1]-P[i-1][1])*k]; }; }
function bandera(M,col,o,q,r,esc,ew,T,pie){
  const {x,y,z,zt,k,g:g0}=pieBandera(T,o,esc,ew);
  pie[q]=[x,y]; const d=[Math.cos(o.yaw),Math.sin(o.yaw)],nn=[-d[1],d[0]],cl=o.s%4,gota=cl===1,F=gota?GOTA:PLUMA; const base=(g0?zt:o.pie||.5*k)+F.pie*k,alto=base+F.h*k; const pt=(u,w,e=0)=>[x+d[0]*u+nn[0]*e,y+d[1]*u+nn[1]*e,z+w]; const wnd=w=>Math.pow(Math.min(1,w/alto),2)*.55;
  const tubo=(P,R,c)=>M.tubo(P.map(p=>pt(p[0],p[1])),R,MAT.liso,c,7,1,P.map(p=>wnd(p[1])));
  // mástil: caña vista, funda de la tela y, en la gota, el trozo de tubo blanco del que sale
  const cana=[]; for(let i=0;i<=16;i++) cana.push([0,base*i/16]); tubo(cana,cana.map(()=>.0105),gota?[.022,.022,.025]:[.60,.61,.62]); if(gota&&g0) tubo(cana.filter((p,i)=>i<2||cana[i-1][1]<zt+.23*k),.0145,BLANCO);   // con los mismos anillos que la caña: al doblarse con el viento no se sale uno del otro
  const eje=[]; if(gota) for(const p of GOTA.m.concat(GOTA.punta)) eje.push([p[0]*k,base+p[1]*k]); else for(let i=0;i<=26;i++){ const h=i/26*PLUMA.h; eje.push([PLUMA.m(h)*k,base+h*k]); }
  tubo(eje,eje.map((_,i)=>(gota?.0165:.0125)*(1-.35*i/eje.length)),gota?[.022,.022,.025]:BLANCO);
  const wv=r()*6,m=gota&&porArco(GOTA.m),f=gota&&porArco(GOTA.f),am=.045*k;
  for(const s of [1,-1]) M.sup(30,6,(a,b)=>{ const t=1-a; let A,B; if(gota){ A=m(t); B=f(t); } else { const h=t*PLUMA.h; A=[PLUMA.m(h),h]; B=[Math.max(PLUMA.f(h),A[0]+.002),h]; }
    const u=A[0]+(B[0]-A[0])*b,h=A[1]+(B[1]-A[1])*b,e=b*(am*Math.sin(a*5+wv)+.5*am*Math.sin(a*12+b*2+wv))+s*.002; const p=pt(u*k,base+h*k,e); return [...p,(cl+.012+.976*Math.min(1,u/F.w))/4,.004+.992*(1-h/F.h),Math.min(1,wnd(base+h*k)+b*.30)]; },s<0?MAT.bandera:MAT.reverso,[1,1,1],s<0);
  // obstáculos: mástil y tela, que cede
  col(0,60+q,x,y,z,x,y,z+base+(gota?.75:1.1)*k,.0125,0,.06,.3); const c=gota?[.36,.92,.26,.40]:[.27,.95,.22,.93]; col(3,60+q,x+d[0]*c[0]*k,y+d[1]*c[0]*k,z+base+c[1]*k,c[2]*k,.02,c[3]*k,1,o.yaw,TELA_B,.25);
}
// Las zonas de paso que rodean algo (una bandera, el poste de una torre) dicen en qué lado lo tienen, «pega» (-1 o 1, a lo ancho), y a qué distancia de su centro, «borde»:
// el cuadro de la guía va pegado ahí, que es por donde se pasa para recorrer lo menos posible. «cima» es hasta qué altura llega eso que se rodea: la punta de la bandera o lo alto de la torre
function bordes(G,C){
  const V=C.filter(c=>c[0]===0&&Math.hypot(c[2]-c[5],c[3]-c[6])<.3); for(const g of G){ if(g.k!=='h') continue; let m=null; for(const c of V){ const x=c[2]-g.x,y=c[3]-g.y,u=x*g.l[0]+y*g.l[1],d=x*g.n[0]+y*g.n[1]; if(Math.abs(d)>.75||Math.max(c[4],c[7])<g.z+.3||Math.min(c[4],c[7])>g.z+1.5) continue; for(const e of g.pega?[g.pega]:[-1,1]){ const r=Math.hypot(u-e*g.w,d); if(r<.75&&(!m||r<m.r-.02)) m={r,e,u:u-e*c[8],c}; } }
    if(m){ g.pega=m.e; g.borde=m.u; g.cima=0; for(const c of V) if(Math.hypot(c[2]-m.c[2],c[3]-m.c[3])<.3) g.cima=Math.max(g.cima,c[4],c[7]); for(const c of C) if(c[0]===3&&c[1]===m.c[1]&&c[1]>=60) g.cima=Math.max(g.cima,c[4]+c[7]); } else { g.borde=(g.pega||0)*g.w; } }
}
function construyePista(T,op={}){
  const M=new Malla(),C=[],G=[],pie={}; const esc=T.real?1:op.escala||1,ew=anchoDe(esc); const col=(...a)=>C.push(a);
  // altura del suelo: todo plano
  T.puertas.forEach((q,i)=>{ let g=q; const F=marco3(g.yaw,g.inc||0),{n,l,m}=F; const fis=g.k==='p',real=esc===REAL; if(T.real){ G.push({i,k:g.k,x:g.x,y:g.y,z:g.z,yaw:g.yaw,inc:F.inc,n,l,m,w:g.w,h:g.h,iw:g.iw||g.w,i0:g.i0||0,ih:g.ih||g.h,salida:!!g.salida,meta:!!g.meta,pega:g.pega||0}); return; } if(!fis) g={...g,...zona(T,g,n,l,esc,ew)}; const w=g.w*(fis?ew:1),h=g.h*(fis?esc:1),gz=g.z*(fis?esc:1); const P=(a,z,d=0)=>[g.x+l[0]*a+n[0]*d,g.y+l[1]*a+n[1]*d,gz+z]; const r=azar(i*7+3+(T.id||'x').length);
    const R=real?.016:.0145,bh=real?.30:.36*Math.min(1,esc+.1),mw=real?.30-R:.42*Math.min(1,esc+.1),m0=real?.01:mw*.04,m1=real?mw:mw*.96; const o={i,k:g.k,x:g.x,y:g.y,z:gz,yaw:g.yaw,inc:0,n,l,m,i0:0,w,h,salida:!!g.salida,meta:!!g.meta}; 
    if(fis){ o.iw=real?w-.30:w-mw*.92; o.ih=h-bh; } else { o.iw=w; o.ih=h; } G.push(o); if(!fis) return;
    const S=ESTILO[g.s||0],x0=w-R; const id=100+i;
    // tubos de PVC con codos
    for(const s of [1,-1]){ const pts=[]; for(let k=0;k<=14;k++) pts.push(P(s*x0,h*k/14-(k===0&&g.z<.1?.05:0))); M.tubo(pts,R,MAT.liso,AZUL,8); M.tubo([P(s*x0,h-.075),P(s*x0,h-.03),P(s*x0,h+.012)],.0205,MAT.liso,AZUL.map(v=>v*.92),8); if(g.z>.1) M.tubo([P(s*x0,-.02),P(s*x0,.07)],.0205,MAT.liso,AZUL.map(v=>v*.92),8); const a=P(s*x0,0),b=P(s*x0,h); col(0,id,...a,...b,R,0,.30,.3); }
    { const pts=[]; for(let k=0;k<=24;k++) pts.push(P(-w+2*w*k/24,h-R)); M.tubo(pts,R,MAT.liso,AZUL,8); const a=P(-w,h-R),b=P(w,h-R); col(0,id,...a,...b,R,0,.30,.3); }
    // travesaño de tela (anverso hacia quien llega)
    const ph=r()*6; for(const s of [1,-1]){ const row=s>0?S.f:S.b; M.sup(5,30,(a,b)=>{ const k=Math.min(1,a/.2),u=(b*2-1)*(w-.05),z=h-R-a*(real?bh-R:bh-.0025); const d=.018*Math.sin(b*9+ph)*a+.010*Math.sin(b*23+ph*2+a*3)*a+.006*k; const y=d-s*(.0185-.015*k); const q=P(u,z,y); const uu=s>0?1-b:b; return [...q,uu,(row+.02+.96*a)/8,.16*a]; },MAT.banner,[1,1,1],s<0); }
    { const c=P(0,h-bh/2); col(3,id,...c,.012,w-.04,bh/2,-3,g.yaw,TELA,.25); }
    // la tela abraza el tubo de arriba y sigue sin costura con el travesaño (mismos puntos en la unión): el tubo solo asoma en las esquinas y al pie
    for(const s of [1,-1]) M.sup(3,30,(a,b)=>{ const t=a*Math.PI/2; const q=P((b*2-1)*(w-.05),h-R+.0170*Math.cos(t),-s*.0185*Math.sin(t)); return [...q,s>0?1-b:b,((s>0?S.f:S.b)+.02)/8,0]; },MAT.banner,[1,1,1],s<0);
    // mangas: van del travesaño casi hasta el suelo, con el borde de dentro suelto
    for(const s of [1,-1]){ const tw=(r()-.35)*.20*(r()<.5?1:-1),wv=r()*6,zb=(real?.19:.26)+.05*r(),zt=h-bh+.01; for(const f of [1,-1]){ const cl=f>0?S.m:S.mb; M.sup(20,5,(a,b)=>{ const z=zt+(zb-zt)*a; const wd=real?mw:mw*(.80+.20*Math.min(1,a*1.6)); const u=s*(x0-b*wd); const loose=b*(.25+.75*Math.sin(Math.PI*Math.min(1,.15+a*.80))); const d=loose*(tw+.035*Math.sin(a*7+wv)+.018*Math.sin(a*17+wv*2)*b)-f*.003; const q=P(u,z,d); return [...q,(cl+.02+.96*b)/8,.004+.992*a,b*(.22+.5*a)]; },MAT.manga,[1,1,1],(s>0)!==(f>0)); }
      for(const f of [1,-1]){ const cl=f>0?S.m:S.mb; M.sup(20,6,(a,b)=>{ const t=(b-.5)*Math.PI; const q=P(s*(x0+.0168*Math.sin(t)),zt+(zb-zt)*a,-f*.0168*Math.cos(t)); return [...q,(cl+.02+.035*(1-b))/8,.004+.992*a,.05*a]; },MAT.manga,[1,1,1],(s>0)!==(f>0)); }
      const c=P(s*(x0-(m0+m1)/2),(zt+zb)/2); col(3,id,...c,.02,(m1-m0)/2,(zt-zb)/2,-2*s,g.yaw,TELA,.25); } });
  for(const [q,o] of T.objetos.entries()){ const r=azar(q*13+5);
    if(o.k==='bandera') bandera(M,col,o,q,r,esc,ew,T,pie);
    if(o.k==='cono'){ const h=o.h; M.torno(o.x,o.y,0,[[h*.42,0],[h*.42,.02],[h*.31,.024],[h*.27,h*.08],[h*.055,h*.985],[h*.035,h],[0,h]],MAT.liso,[.82,.12,.02],18); M.torno(o.x,o.y,0,[[h*.202,h*.38],[h*.138,h*.66]].map(p=>[p[0]+.002,p[1]]),MAT.liso,BLANCO,18); col(0,60+q,o.x,o.y,0,o.x,o.y,h*.9,h*.13,0,.10,.4); }
    if(o.k==='parrilla'){ col(1,59,o.x,o.y,.004,.70,1.75,.012,0,o.yaw,0,.8); }
  }
  const O=T.estructuras?levanta(M,col,T.estructuras):null;
  bordes(G,C);
  // lonas cerradas, con su marco (N, normal; F y G, los dos lados), para dibujar la bolsa que hacen al empujarlas
  const lonas=C.filter(c=>c[0]===5).map(c=>{ const K=marco3(c[9],c[12]||0),E=[K.n,K.l,K.m],k=c[5]<c[6]?0:1; return {p:[c[2],c[3],c[4]],N:E[k],F:E[1-k],G:E[2],a:c[6-k],b:c[7],i:c[8],s:0}; });
  return {malla:M.fin(),col:C,puertas:G,pie,lonas,zonas:O?O.zonas:{}};
}
// ---------------------------------------------------------------- lógica de vuelta
class Carrera{
  constructor(P,vueltas){ this.P=P; this.N=vueltas; this.reset(); }
  reset(){ this.sig=0; this.vuelta=0; this.t0=null; this.tv=null; this.tiempos=[]; this.parc=[]; this.fin=false; this.ult=null; this.fallo=0; this.total=null; this.fuera=null; }
  // segmento recorrido (a->b) con sus tiempos; devuelve lista de sucesos
  paso(a,b,ta,tb){ if(this.fin||!this.P.length) return null; const g=this.P[this.sig],{n,l,m}=g; const da=(a[0]-g.x)*n[0]+(a[1]-g.y)*n[1]+(a[2]-g.z)*n[2],db=(b[0]-g.x)*n[0]+(b[1]-g.y)*n[1]+(b[2]-g.z)*n[2]; if(!(da<0&&db>=0)) return null; const s=da/(da-db),x=a[0]+(b[0]-a[0])*s-g.x,y=a[1]+(b[1]-a[1])*s-g.y,z=a[2]+(b[2]-a[2])*s-g.z,u=x*l[0]+y*l[1],q=x*m[0]+y*m[1]+z*m[2]; if(Math.abs(u)>g.w||q<-.05||q>g.h){ this.fuera={puerta:this.sig,u,z:q,t:tb}; return null; } const t=ta+(tb-ta)*s; const ev={puerta:g.i,t};
    if(this.t0===null){ if(!(g.salida||this.sig===0)) return null; this.t0=t; this.tv=t; ev.salida=true; }
    else if(this.sig===0&&this.vuelta>0&&!this.P.some(p=>p.meta)){ }
    this.parc.push(t-this.t0); const ultima=this.sig===this.P.length-1; this.sig=(this.sig+1)%this.P.length;
    // la meta cierra la vuelta; si salida y meta son la misma puerta, la vuelta se cierra al volver a cruzarla
    const mismo=this.P[0].meta&&this.P[0].salida; if((g.meta&&!mismo&&!ev.salida)||(mismo&&g.i===0&&!ev.salida)||(ultima&&!mismo&&!this.P.some(p=>p.meta))){ const tv=t-this.tv; this.tiempos.push(tv); this.tv=t; this.vuelta++; ev.vuelta=tv; if(this.vuelta>=this.N){ this.fin=true; this.total=t-this.t0; ev.fin=this.total; } }
    this.ult=ev; return ev; }
  // metros que se ha pasado de largo la puerta que tocaba: ha rebasado su plano por fuera, pero cerca, y sigue al otro lado; si no, 0
  pasado(p){ const F=this.fuera,g=this.P[this.sig]; if(!F||!p||this.fin||F.puerta!==this.sig||Math.abs(F.u)>g.w+3||F.z>g.h+3) return 0; return Math.max(0,(p[0]-g.x)*g.n[0]+(p[1]-g.y)*g.n[1]+(p[2]-g.z)*g.n[2]); }
}
if(typeof module!=='undefined') module.exports={Malla,MAT,construyePista,Carrera,REAL};
