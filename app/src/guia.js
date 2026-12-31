// Guía de carrera: la trazada, como una cinta de flechas que pasa bajo el dron, y encendido el hueco por el que toca pasar. El siguiente, más tenue y en otro color
'use strict';
const G_CINTA=60,G_MARCO=61,G_VELO=62,G_ZONA=63;
const AHORA=[.10,.95,.36],LUEGO=[1,.56,.05],REVES=[1,.16,.10];
// Por dónde se cruza cada paso cuando no hay trazada del piloto automático: las puertas, por el centro; las zonas junto a una bandera, por donde el
// camino entre el paso anterior y el siguiente sale más corto
function cruces(P){
  const n=P.length,C=P.map(g=>({u:0,z:g.k==='h'?g.z+1.3:0,q:g.i0?(g.i0+g.ih)/2:(g.ih||g.h)*.52})),w=(i)=>{ const g=P[(i+n)%n],c=C[(i+n)%n]; return g.k==='h'?[g.x+g.l[0]*c.u,g.y+g.l[1]*c.u,c.z]:enMarco([g.x,g.y,g.z],g,0,c.q); };
  for(let v=0;v<40;v++) P.forEach((g,i)=>{ if(g.k!=='h') return; const a=w(i-1),b=w(i+1),q=p=>(p[0]-g.x)*g.l[0]+(p[1]-g.y)*g.l[1],m=Math.max(0,g.w-1.3); C[i].u=Math.max(-m,Math.min(m,(q(a)+q(b))/2)); C[i].z=Math.max(g.z+.9,Math.min(g.z+g.h-.9,(a[2]+b[2])/2)); });
  return P.map((g,i)=>w(i));
}
// curva suave por esos puntos, en orden y en su sentido: [x, y, z, paso]
function recorrido(P,k=14){
  const Q=P[0]&&P[0].l?P:P.map(g=>({...g,...marco3(g.yaw,g.inc||0)})),C=cruces(Q),o=[],n=P.length; for(let i=0;i<n;i++) for(let q=0;q<k;q++) o.push([..._arco(C[i],Q[i].n,C[(i+1)%n],Q[(i+1)%n].n,q/k),i]); return o;
}
function _arco(a,na,b,nb,t){ const d=Math.hypot(b[0]-a[0],b[1]-a[1],b[2]-a[2]),m=Math.max(2.5,d*.95),t2=t*t,t3=t2*t,h0=2*t3-3*t2+1,h1=t3-2*t2+t,h2=-2*t3+3*t2,h3=t3-t2; return [0,1,2].map(j=>a[j]*h0+na[j]*m*h1+b[j]*h2+nb[j]*m*h3); }

class Guia{
  constructor(M){ this.M=M; this.b=[]; this.fa=0; }
  // tramos[0] va de la parrilla a la primera puerta; tramos[i], a la puerta i; tramos[n] cierra la vuelta. Cada punto: posición y aceleración
  _tramos(P,L,sal){
    const n=P.length; if(L){ const tr=new Trazada(L),C=new Carrera(P,1e9),dt=1/200,T=[[]],X=[]; let a=null; for(let t=0;t<tr.ts+2.3*tr.tv&&T.length<n+2;t+=dt){ const s=tr.en(t); if(a){ const e=C.paso(a,s.p,t-dt,t); if(e){ X.push(s.p); T.push([]); } } T[T.length-1].push([...s.p,...s.a]); a=s.p; } if(T.length===n+2) return {T:T.slice(0,n+1),X:X.slice(0,n)}; }
    const c=cruces(P),k=48,T=[],R=(a,na,b,nb)=>{ const l=[]; for(let i=0;i<=k;i++) l.push(_arco(a,na,b,nb,i/k)); return l.map((p,i)=>{ const q=l[Math.max(0,i-1)],r=l[Math.min(k,i+1)],d=Math.hypot(r[0]-q[0],r[1]-q[1],r[2]-q[2])/2||1; return [...p,...[0,1,2].map(j=>i&&i<k?(r[j]+q[j]-2*p[j])/(d*d)*110:0)]; }); };
    T.push(R([sal[0],sal[1],.6],[Math.cos(sal[3]),Math.sin(sal[3]),0],c[0],P[0].n)); for(let i=0;i<n;i++) T.push(R(c[i],P[i].n,c[(i+1)%n],P[(i+1)%n].n)); return {T,X:c};
  }
  // la cinta va por debajo de la trazada y con el peralte del dron, así que quien la sigue la ve siempre bajo los pies
  _cinta(Q,S){
    const m=new Malla(),L={p:[],s:[]}; let U=[0,0,9.8],r=null,ult=null,s=S; const pon=(q,f)=>{ L.p.push(q); L.s.push(s); for(let j=0;j<3;j++) U[j]+=((q[3+j]||0)+(j===2?9.8:0)-U[j])*.22; const x=vcr(f,U),lx=Math.hypot(...x); if(lx>1.2||!r) r=lx>1e-3?x.map(v=>v/lx):[f[1],-f[0],0]; const u=vcr(r,f),o=m.n; for(const y of [-1,1]){ const p=[0,1,2].map(j=>q[j]-u[j]*.42+r[j]*y*.23); m.v(p[0],p[1],Math.max(.05,p[2]),...u,...f,y,s,G_CINTA,[1,1,1]); } if(o>=2) m.idx.push(o-2,o-1,o,o-1,o+1,o); };
    for(let i=0;i<Q.length;i++){ const p=Q[i]; if(ult){ const d=[p[0]-ult[0],p[1]-ult[1],p[2]-ult[2]],h=Math.hypot(...d); if(h<.28&&i<Q.length-1) continue; if(h<1e-4) continue; s+=h; pon(p,d.map(v=>v/h)); ult=p; } else { const q=Q[Math.min(Q.length-1,3)],d=[q[0]-p[0],q[1]-p[1],q[2]-p[2]],h=Math.hypot(...d)||1; pon(p,d.map(v=>v/h)); ult=p; } }
    return [m.fin(),s,L];
  }
  // hueco de una puerta: el que dejan las telas. Donde no hay puerta, un cuadro como el de una puerta de 2 m, pegado a lo que se rodea (la bandera, el poste de la torre) y
  // apoyado en el suelo o en lo que se pasa por encima: por ahí es más corto. Si se pasa más alto, sube con el dron, pero nunca se despega: ni de la punta de la bandera o la torre, ni de la puerta que tenga debajo. Si hace falta, se estira. Si no se rodea nada, alrededor de por donde pasa la trazada
  _hueco(g,x){
    const m=new Malla(),pt=g.k!=='h',e=pt?-.05:0,N=g.n,L=g.l,Z=g.m; let W=g.iw,u0=0,z0=Math.max(.04,g.i0),z1=g.ih;
    if(!pt){ const pe=g.pega||0,u=(x[0]-g.x)*L[0]+(x[1]-g.y)*L[1],z=x[2]-g.z; W=pe?Math.min(g.w,Math.max(1,(Math.abs(u-g.borde)+.35)/2)):Math.min(g.w,1.2); u0=pe?g.borde-pe*W:Math.max(W-g.w,Math.min(g.w-W,u)); z0=z<1.75?.04:z-1; z1=z0+1.96; if(g.z>.5){ z0=.04; z1=Math.max(2,z+.4); } else if(g.cima){ z0=Math.max(.04,Math.min(z0,g.cima-g.z-1.96)); z1=Math.max(z0+1.96,z+.2); } }
    const H=(z1-z0)/2; this.c=enMarco([g.x,g.y,g.z],g,u0,(z0+z1)/2);
    const P=(a,b)=>enMarco(this.c,g,a,b,e),mat=pt?G_MARCO:G_ZONA;
    // cada barra, en el plano de la puerta y otra vez de canto, para que también se vea de lado
    for(const [ca,cb,D,l,F] of [[W,0,Z,H,L],[-W,0,Z,H,L.map(v=>-v)],[0,H,L,W,Z],[0,-H,L,W,Z.map(v=>-v)]]) for(const K of [F,N]){ const o=m.n; for(const s of [-1,1]) for(const y of [-1,1]){ const p=P(ca,cb).map((v,j)=>v+D[j]*l*s),t=[0,1,2].map(j=>K[j]*y+D[j]*s); m.v(...p,...N,...t,y,l*s,mat,[l/10,0,0]); } m.idx.push(o,o+1,o+2,o+1,o+3,o+2); }
    const o=m.n; for(const s of [-1,1]) for(const y of [-1,1]) m.v(...P(s*W,y*H),...N,...L,s*W,y*H,G_VELO,[W/10,H/10,pt?.1:.05]); m.idx.push(o,o+1,o+2,o+1,o+3,o+2); return [m.fin(),this.c];
  }
  monta(P,L,sal,base){
    const M=this.M,B=M.B; this.quita(); this.P=P; this.base=base; this.n=P.length; if(!P.length) return []; const {T,X}=this._tramos(P,L,sal); let s=0; const M3=[]; this.lin=[]; this.av=null; for(const t of T){ const [k,s1,l]=this._cinta(t,s); s=s1; M3.push(k); this.lin.push(l); } this.cen=[]; P.forEach((g,i)=>{ const [k,c]=this._hueco(g,X[i]); M3.push(k); this.cen.push(c); });
    this.b=M3.map(k=>({v:M._buf(k.v,B.VERTEX),i:M._buf(k.i,B.INDEX),n:k.i.length})); return this.b;
  }
  quita(){ this.b.forEach(g=>{ g.v.destroy(); g.i.destroy(); }); this.b=[]; }
  // por dónde va el dron dentro del tramo: lo ya recorrido se borra, que en las curvas cerradas vuelve a quedar delante. Busca cerca de lo último y, si se
  // ha perdido, en todo el tramo
  _avance(k,o){ const L=this.lin[k],d=i=>(L.p[i][0]-o[0])**2+(L.p[i][1]-o[1])**2+(L.p[i][2]-o[2])**2,busca=(a,b)=>{ let m=a; for(let i=a;i<b;i++) if(d(i)<d(m)) m=i; return m; }; let i=this.av&&this.av.k===k?busca(Math.max(0,this.av.i-6),Math.min(L.p.length,this.av.i+24)):0; if(d(i)>16) i=busca(0,L.p.length); this.av={k,i}; return L.s[i]; }
  // qué se dibuja: C, la carrera; modo, 'completa' o 'puertas'; o, la cámara
  lista(C,modo,o,t){
    if(C.fin||!this.n) return []; const n=this.n,i=C.sig,j=(i+1)%n,ultima=C.vuelta===C.N-1&&i===n-1&&!this.P.some(p=>p.meta)||C.vuelta===C.N-1&&!!this.P[i].meta&&!this.P[i].salida,E=[],g=this.P[i],c=this.cen[i],k=Math.min(1,C.pasado(o)/2),K=AHORA.map((v,q)=>v+(REVES[q]-v)*k),I={p:[-99,0,0],q:[0,0,0,1]},la=.86+.14*Math.sin(t*7);
    const ti=C.t0===null?0:i===0?n:i; if(modo==='completa'){ if(!ultima) E.push({...I,c:[...LUEGO,.42],m:this.base+(j===0?n:j),t:'guia'}); E.push({...I,p:[this._avance(ti,o),0,0],c:[...AHORA,.9],m:this.base+ti,t:'guia'}); }
    if(!ultima) E.push({...I,c:[...LUEGO,.55],m:this.base+n+1+j,t:'guia'}); E.push({...I,c:[...K,la],m:this.base+n+1+i,t:'hueco'}); return E;
  }
  // ¿con la velocidad que lleva cruza el hueco enseguida? Con la cámara inclinada, el hueco se sale por abajo en los últimos metros
  _entra(C,o,v){ const g=this.P[C.sig],c=this.cen[C.sig],e=k=>(o[0]-c[0])*k[0]+(o[1]-c[1])*k[1]+(o[2]-c[2])*k[2],w=k=>v[0]*k[0]+v[1]*k[1]+v[2]*k[2],a=e(g.n),vn=w(g.n); if(vn<1||a>.3) return false; const t=Math.max(0,-a/vn); return t<.6&&Math.abs(e(g.l)+w(g.l)*t)<1.6&&Math.abs(e(g.m)+w(g.m)*t)<1.4; }
  // flecha en el borde de la imagen cuando el hueco siguiente no se ve: [x, y, ángulo, opacidad]
  flecha(C,po,q,l,asp,vel){
    let a=0,x=.5,y=.5,g=0; if(!C.fin&&this.n&&!this._entra(C,po,vel)){ const c=this.cen[C.sig],v=qrot(qinv(q),[c[0]-po[0],c[1]-po[1],c[2]-po[2]]),h=Math.hypot(v[0],v[1])||1e-6,k=Math.tan(LENTE_K*Math.atan2(h,v[2])),sx=v[0]/h*k/l.tx,sy=v[1]/h*k/l.ty; if(Math.max(Math.abs(sx),Math.abs(sy))>.94||v[2]<-.2){ a=1; const dx=v[0]/h,dy=v[1]/h,R=Math.min(.415*asp/Math.max(1e-3,Math.abs(dx)),.37/Math.max(1e-3,Math.abs(dy))); x=.5+dx*R/asp; y=.5+dy*R; g=Math.atan2(dy,dx); this.uf=[x,y,g]; } }
    this.fa+=(a-this.fa)*.22; return this.uf&&this.fa>.02?[...this.uf,this.fa]:[0,0,0,0];
  }
}
if(typeof module!=='undefined') module.exports={Guia,recorrido,cruces};
