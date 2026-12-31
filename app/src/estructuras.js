// Estructuras de tubo y tela con más de un hueco: torres de varios pisos, ventanas altas, cubos en los que se entra en picado y vallas. Todo son módulos de
// 2 m, los tubos de Pirque. Los pasos (T.puertas) van aparte: aquí solo se levanta lo que se ve y lo que se toca
'use strict';
// Marco de un plano: n, normal hacia donde se pasa; l, hacia la izquierda; m, hacia arriba dentro del plano. inc 0, vertical; -90°, trampilla que se cruza
// bajando, con m hacia delante
function marco3(yaw,inc=0){ const c=Math.cos(yaw),s=Math.sin(yaw),ci=Math.cos(inc),si=Math.sin(inc); return {yaw,inc,n:inc?[c*ci,s*ci,si]:[c,s,0],l:[-s,c,0],m:inc?[-c*si,-s*si,ci]:[0,0,1]}; }
const enMarco=(o,F,a,z,d=0)=>[0,1,2].map(k=>o[k]+F.l[k]*a+F.m[k]*z+F.n[k]*d);
// impresos propios de esta pista: capa 24 (lonas de 2 × 2 m, en cuatro casillas) y 25 (travesaños en filas de 154 píxeles y mangas en columnas de 96, de 1024)
const FAJA=154/1024,MANGA=96/1024,ENVES=[.50,.50,.53];
class Obra{
  constructor(M,col){ this.M=M; this.col=col; this.ya=new Set(); this.R=.016; this.zonas={}; this.nt=0; }
  // tubo de PVC con sus codos; los que comparten dos módulos se ponen una vez
  tubo(a,b,id){
    const k=[a,b].map(p=>p.map(x=>Math.round(x*50)).join()).sort().join('|'); if(this.ya.has(k)) return; this.ya.add(k); this.nt++; const M=this.M,R=this.R,n=Math.max(2,Math.round(Math.hypot(b[0]-a[0],b[1]-a[1],b[2]-a[2])*7)),d=[0,1,2].map(q=>b[q]-a[q]),P=[]; for(let i=0;i<=n;i++) P.push(a.map((x,q)=>x+d[q]*i/n-(q===2&&i===0&&a[2]<.05?.05:0)));
    M.tubo(P,R,MAT.liso,AZUL,8); const L=Math.hypot(...d),u=d.map(x=>x/L); for(const [p,s] of [[a,1],[b,-1]]){ if(p[2]<.05) continue; M.tubo([0,.035,.075].map(t=>p.map((x,q)=>x+u[q]*s*t)),.0205,MAT.liso,AZUL.map(v=>v*.92),8); } this.col(0,id,...a,...b,R,0,.30,.3);
  }
  // tira de tela de 30 cm cosida a un tubo, impresa por las dos caras: el travesaño cuelga de él y la manga cae a su lado. o, un extremo del tubo; e, a lo largo (largo L); s, hacia el borde suelto; n, hacia donde se pasa
  tira(o,e,s,n,L,ancho,uv,r,id,F,fijo){
    const M=this.M,R=this.R,f0=r()*6,tw=(r()-.35)*.10*(r()<.5?1:-1),na=Math.max(6,Math.round(L*10)),P=(t,w,d)=>[0,1,2].map(q=>o[q]+e[q]*t+s[q]*w+n[q]*d);
    for(const c of [1,-1]){ M.sup(na,5,(a,b)=>{ const t=a*L,w=R*.6+b*(ancho-R*.6),lo=fijo?Math.sin(Math.PI*b)*.25:b; const d=lo*(tw*Math.sin(Math.PI*Math.min(1,.12+a*.8))+.020*Math.sin(t*4.4+f0)+.010*Math.sin(t*11+f0*2)*b)-c*(.0185-.0150*Math.min(1,b*4)); return [...P(t,w,d),...uv(a,.05+.95*b,c),(fijo?.05:b*.26)]; },25,c>0?[1,1,1]:ENVES,c>0);
      M.sup(na,4,(a,b)=>{ const g=b*Math.PI/2; return [...P(a*L,-.0172*Math.cos(g)+.0172*.6*(b>.99?1:0),-c*.0178*Math.sin(g)),...uv(a,.05*b,c),0]; },25,c>0?[1,1,1]:ENVES,c>0); }
    // obstáculo: hoja sujeta por el tubo y suelta por el otro canto
    const c=P(L/2,ancho/2+R*.5,0),h=(ancho-R)/2,vert=Math.abs(e[2]*F.m[2]+e[0]*F.m[0]+e[1]*F.m[1])>.9,sg=vert?Math.sign(s[0]*F.l[0]+s[1]*F.l[1]):Math.sign(s[0]*F.m[0]+s[1]*F.m[1]+s[2]*F.m[2]); if(vert) this.col(3,id,...c,.02,h,L/2-.02,2*sg,F.yaw,TELA,.25,F.inc); else this.col(3,id,...c,.02,L/2-.02,h,3*sg,F.yaw,TELA,.25,F.inc);
  }
  // lona cerrada entre cuatro puntos (izquierda abajo, derecha abajo, derecha arriba, izquierda arriba, vistos por quien la mira de frente) y n, hacia donde mira esa persona
  // El dibujo va a tamaño real desde el borde de abajo: una lona más baja que 2 m enseña solo la parte de abajo
  lona(Q,n,c,r,id,cols){
    const M=this.M,f=r()*6,com=.035+.03*r(),sg=r()<.5?1:-1,U=c%2,V=c>>1,D=(i,j)=>Math.hypot(Q[i][0]-Q[j][0],Q[i][1]-Q[j][1],Q[i][2]-Q[j][2]),W=D(0,1),hi=D(0,3),hd=D(1,2),P=(a,b,d)=>[0,1,2].map(q=>(Q[0][q]*(1-b)+Q[1][q]*b)*(1-a)+(Q[3][q]*(1-b)+Q[2][q]*b)*a+n[q]*d);
    for(const s of [1,-1]) M.sup(16,16,(a,b)=>{ const k=Math.sin(Math.PI*a)*Math.sin(Math.PI*b),d=sg*com*k+k*(.010*Math.sin(b*13+f)+.008*Math.sin(a*9+f*2))-s*.003,x=.5+(s>0?b-.5:.5-b)*W/2,z=a*(hi*(1-b)+hd*b)/2; return [...P(a,b,d),(U+.012+.976*x)/2,(V+.012+.976*(1-z))/2,k*.16]; },24,s>0?[1,1,1]:[.86,.86,.88],s<0);
    for(const q of cols) this.col(5,id,...q);
  }
  modulo(e,k,r){
    const F=marco3(e.yaw,e.t==='suelo'?-Math.PI/2:0),id=200+k,w=1,h=2,R=this.R; this.zonas[id]={x:e.x,y:e.y,r:1.25};
    if(e.t==='suelo'){ const o=[e.x-F.m[0]*h/2,e.y-F.m[1]*h/2,e.z],A=[enMarco(o,F,w,0),enMarco(o,F,-w,0),enMarco(o,F,-w,h),enMarco(o,F,w,h)]; for(let i=0;i<4;i++) this.tubo(A[i],A[(i+1)%4],id); this.lona(A,F.n,e.c,r,id,[[...enMarco(o,F,0,h/2),.012,w-R,h/2-R,0,e.yaw,TELA,.25,F.inc]]); return; }
    const o=[e.x,e.y,e.z],p=(a,z,d)=>enMarco(o,F,a,z,d),bi=p(w,0),bd=p(-w,0),ai=p(w,h),ad=p(-w,h); for(const s of [w,-w]){ this.tubo(p(s,0),p(s,h),id); if(e.t==='ventana') for(let z=e.z-2;z>-.1;z-=2) this.tubo([...p(s,0).slice(0,2),z],[...p(s,0).slice(0,2),z+2],id); } this.tubo(ai,ad,id); if(e.t==='ventana') this.tubo(bi,bd,id);
    if(e.t==='lona') this.lona([bi,bd,ad,ai],F.n,e.c,r,id,[[...p(0,h/2),.012,w-R,h/2-R,0,e.yaw,TELA,.25,0]]); else if(e.t!=='hueco') this.vestido(F,p,h,e.e,r,id,false);
  }
  // travesaño y mangas de un hueco; con abajo, tira en los cuatro lados (trampillas)
  vestido(F,p,h,est,r,id,abajo){
    const w=1,A=.30,neg=v=>v.map(x=>-x),fila=est; this.tira(p(w,h),neg(F.l),neg(F.m),F.n,2*w,A,(a,b,c)=>[c>0?a:1-a,(fila+.03+.94*b)*FAJA],r,id,F,abajo); if(abajo) this.tira(p(w,0),neg(F.l),F.m,F.n,2*w,A,(a,b,c)=>[c>0?a:1-a,(fila+.03+.94*b)*FAJA],r,id,F,true);
    const z0=abajo?A:.10+.05*r(),L=h-A-z0+.01,V0=470/1024,VH=540/1024; for(const s of [1,-1]) this.tira(p(s*w,h-A+.01),neg(F.m),F.l.map(x=>-x*s),F.n,L,A,(a,b,c)=>[(fila*2+(s>0?0:1)+(.04+.92*(s*c>0?b:1-b)))*MANGA,V0+VH*(.004+.992*a)],r,id,F,abajo);
  }
  // cubo: dos postes bajos a la entrada y dos altos a la salida, techo inclinado abierto, lados y entrada con lona
  cubo(e,k,r){
    const F=marco3(e.yaw),id=200+k,R=this.R,o=[e.x,e.y,0],p=(a,x,z)=>enMarco(o,F,a,z,x-e.fondo),inc=Math.atan2(e.h1-e.h0,e.fondo); this.zonas[id]={x:e.x-F.n[0]*e.fondo/2,y:e.y-F.n[1]*e.fondo/2,r:1.45};
    for(const s of [1,-1]){ this.tubo(p(s,0,0),p(s,0,e.h0),id); this.tubo(p(s,e.fondo,0),p(s,e.fondo,e.h1),id); this.tubo(p(s,0,e.h0),p(s,e.fondo,e.h1),id); } this.tubo(p(1,0,e.h0),p(-1,0,e.h0),id); this.tubo(p(1,e.fondo,e.h1),p(-1,e.fondo,e.h1),id);
    const T=marco3(e.yaw,inc-Math.PI/2); this.vestido(T,(a,z,d)=>enMarco(p(0,0,e.h0),T,a,z,d),2,e.e,r,id,true);
    this.lona([p(1,0,0),p(-1,0,0),p(-1,0,e.h0),p(1,0,e.h0)],F.n,1,r,id,[[...p(0,0,e.h0/2),.012,1-R,e.h0/2-R,0,e.yaw,TELA,.25,0]]);   // lona de la entrada
    for(const s of [1,-1]){ const N=F.l.map(x=>-x*s),Q=s>0?[p(s,e.fondo,0),p(s,0,0),p(s,0,e.h0),p(s,e.fondo,e.h1)]:[p(s,0,0),p(s,e.fondo,0),p(s,e.fondo,e.h1),p(s,0,e.h0)],zm=(e.h0+e.h1)/2; this.lona(Q,N,e.c,r,id,[[...p(s,e.fondo/2,zm/2),e.fondo/2-R,.012,zm/2-R,(e.h1-e.h0)/e.fondo,e.yaw,TELA,.25,0]]); }
  }
  valla(e,k,r){ const F=marco3(e.yaw),id=200+k,p=(a,z,d)=>enMarco([e.x,e.y,0],F,a,z,d),R=this.R; this.zonas[id]={x:e.x,y:e.y,r:1.25}; for(const s of [1,-1]) this.tubo(p(s*e.w,0),p(s*e.w,e.h),id); this.tubo(p(e.w,e.h),p(-e.w,e.h),id); this.lona([p(e.w,.02),p(-e.w,.02),p(-e.w,e.h),p(e.w,e.h)],F.n,e.c,r,id,[[...p(0,e.h/2),.012,e.w-R,e.h/2-R,0,e.yaw,TELA,.25,0]]); }
}
function levanta(M,col,E){ const O=new Obra(M,col); E.forEach((e,k)=>{ const r=azar(k*11+7); if(e.k==='mod') O.modulo(e,k,r); else if(e.k==='cubo') O.cubo(e,k,r); else if(e.k==='valla') O.valla(e,k,r); }); return O; }
if(typeof module!=='undefined') module.exports={marco3,enMarco,levanta};
