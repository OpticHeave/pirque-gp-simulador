// Piloto automático: sigue una trazada precalculada moviendo las palancas de una emisora virtual. Pasa por el mismo Betaflight y la misma física que una persona.
'use strict';
class Trazada{
  // L: {salida:{T,p,v,a,entra}, T,p,v,a}: vuelta periódica más un tramo de salida
  constructor(L){ this.L=L; this.M=L.T.length; this.S=L.salida; this.ts=this.S?this.S.T.reduce((a,b)=>a+b,0):0; this.tv=L.T.reduce((a,b)=>a+b,0); this.fe=this.S?L.T.slice(0,this.S.entra).reduce((a,b)=>a+b,0)/this.tv:0; }
  _h(p,v,a,q,w,b,T,t){ const s=t/T,s2=s*s,s3=s2*s,s4=s3*s,s5=s4*s,f=[1-10*s3+15*s4-6*s5,s-6*s3+8*s4-3*s5,.5*s2-1.5*s3+1.5*s4-.5*s5,10*s3-15*s4+6*s5,-4*s3+7*s4-3*s5,.5*s3-s4+.5*s5],d=[-30*s2+60*s3-30*s4,1-18*s2+32*s3-15*s4,s-4.5*s2+6*s3-2.5*s4,30*s2-60*s3+30*s4,-12*s2+28*s3-15*s4,1.5*s2-4*s3+2.5*s4],g=[-60*s+180*s2-120*s3,-36*s+96*s2-60*s3,1-9*s+18*s2-10*s3,60*s-180*s2+120*s3,-24*s+84*s2-60*s3,3*s-12*s2+10*s3];
    const C=[0,1,2].map(k=>[p[k],v[k]*T,a[k]*T*T,q[k],w[k]*T,b[k]*T*T]),e=(F,n)=>C.map(c=>c.reduce((x,y,i)=>x+y*F[i],0)/T**n); return {p:e(f,0),v:e(d,1),a:e(g,2)}; }
  en(t){ const L=this.L,S=this.S; if(S&&t<this.ts){ let i=0; t=Math.max(0,t); while(t>S.T[i]&&i<S.T.length-1) t-=S.T[i++]; const u=i===S.T.length-1; return this._h(S.p[i],S.v[i],S.a[i],u?L.p[S.entra]:S.p[i+1],u?L.v[S.entra]:S.v[i+1],u?L.a[S.entra]:S.a[i+1],S.T[i],Math.min(t,S.T[i])); }
    t-=this.ts; let i=S?S.entra:0; for(let k=0;k<i;k++) t+=L.T[k]; t%=this.tv; i=0; while(t>L.T[i]&&i<this.M-1) t-=L.T[i++]; const j=(i+1)%this.M; return this._h(L.p[i],L.v[i],L.a[i],L.p[j],L.v[j],L.a[j],L.T[i],t); }
  // hacia dónde apunta el morro (el eje entero, a intervalos iguales), si la trazada lo trae: mira al paso que viene y, antes de cruzarlo, ya al siguiente
  mira(t){ const L=this.L,S=this.S,sal=S&&t<this.ts,R=sal?S.mira:L.mira,n=R.length,x=sal?Math.min(n-1.001,Math.max(0,t/this.ts*(n-1))):(((t-this.ts)/this.tv+this.fe)%1+1)%1*n,g=j=>R[sal?Math.max(0,Math.min(n-1,j)):(j%n+n)%n],i=Math.floor(x),f=x-i,a=g(i-1),b=g(i),c=g(i+1),d=g(i+2); return vnz([0,1,2].map(k=>b[k]+.5*f*(c[k]-a[k]+f*(2*a[k]-5*b[k]+4*c[k]-d[k]+f*(3*(b[k]-c[k])+d[k]-a[k]))))); }
}
class Piloto{
  constructor(J,L){ this.J=J; this.tr=new Trazada(L); this.c=new Float32Array(16).fill(988); const l=k=>{ const s=J.N.lee(k); return s?s.split('=')[1].trim():null; }; const tipo=l('rates_type')||'ACTUAL';
    this.f=['roll','pitch','yaw'].map(e=>{ const a=+l(e+'_rc_rate'),b=+l(e+'_srate'),c=+l(e+'_expo'); return x=>tasa(tipo,a,b,c,x); }); const P=J.parametros?J.parametros():{...J.D.p,...PALAS[J.D.palas[0]].p}; this.m=P.mass; this.kd=P.mass/(2*1.138*Math.PI*P.p_d*P.p_d); this._gas(); this.reinicia(); }
  // tabla de empuje de los cuatro motores según ciclo y velocidad axial, para anticipar el gas
  _gas(){ const N=this.J.N,V=J_volt(this.J.D.p); this.V=[0,8,16,24,32]; this.U=[.06,.12,.2,.3,.4,.5,.62,.75,.88,1]; this.tab=this.V.map(v=>this.U.map(u=>4*N.banco(V,u,v,0).T)); }
  gas(T,vc){ const V=this.V,U=this.U; vc=Math.max(0,Math.min(31.9,vc)); const i=Math.floor(vc/8),f=vc/8-i; let a=null; for(let k=0;k<U.length;k++){ const y=this.tab[i][k]*(1-f)+this.tab[i+1][k]*f; if(y>=T){ if(!k) return U[0]*Math.max(0,T/y); return U[k-1]+(U[k]-U[k-1])*(T-a)/(y-a); } a=y; } return 1; }
  reinicia(){ this.tau=0; this.int=0; this.ie=[0,0,0]; this.t0=null; this.ta=null; this.k=1; this.qr=null; this.fin=false; }
  // aceleración que tienen que dar los motores: la de la trazada, la gravedad y lo que frenan el cuerpo (al aire y metido en el chorro de las palas) y los discos, en ejes del dron
  _postura(t){ const r=this.tr.en(t),p=this.J.D.p,c=.569/this.m,h=this._rumbo(t),v=r.v,g=9.794,a0=[r.a[0],r.a[1],r.a[2]+g]; let f=a0,q=this._q(f,h);
    for(let k=0;k<3;k++){ const b=qrot(qinv(q),v),T=Math.max(1,Math.hypot(...f)),x=b[0]*b[0]+b[1]*b[1],G=this.kd*T; let vi=1.5; for(let i=0;i<8;i++) vi=.5*vi+.5*G/Math.max(.5,Math.sqrt(x+(b[2]+vi)**2));
      const W=Math.abs(b[2]+2*vi),ah=p.cda_x*Math.abs(b[0])+p.cda_y*Math.abs(b[1]),kl=(this.J.D.kl||.12)*((T/g)**.65+.07*Math.max(0,b[2])),d=qrot(q,[b[0]*(c*Math.hypot(.9*p.cda_x*W,ah)+kl),b[1]*(c*Math.hypot(1.8*p.cda_y*W,ah)+kl),b[2]*c*(ah+p.cda_z*Math.abs(b[2]))]);
      f=[a0[0]+d[0],a0[1]+d[1],a0[2]+d[2]]; q=this._q(f,h); } return {r,f,q}; }
  // el morro mira a donde diga la trazada y, si no lo dice, hacia donde estará el dron dentro de un instante
  _rumbo(t){ if(this.tr.L.mira) return this.tr.mira(Math.max(0,t)); const a=this.tr.en(t),b=this.tr.en(t+.42); const d=[b.p[0]-a.p[0],b.p[1]-a.p[1]],l=Math.hypot(...d); return l>.15?[d[0]/l,d[1]/l]:(this.ru||[Math.cos(this.J.salida[3]),Math.sin(this.J.salida[3])]); }
  _q(f,h){ const z=vnz(f); let y=vcr(z,[h[0],h[1],h[2]||0]); if(Math.hypot(...y)<.05) y=[-h[1],h[0],0]; y=vnz(y); const x=vcr(y,z); return qdeBase(x,y,z); }
  canales(s,t){
    const c=this.c; if(this.t0===null){ this.t0=t; this.ta=t; } const dt=Math.min(.02,Math.max(0,t-this.ta)); this.ta=t; c[4]=988;c[5]=2012;c[7]=2012; c[0]=c[1]=c[3]=1500; c[2]=988; if(t-this.t0<.25) return c; c[4]=2012; if(!s[42]||t-this.t0<.45) return c;
    const p=[s[0],s[1],s[2]],v=[s[3],s[4],s[5]],q=[s[6],s[7],s[8],s[9]]; const A=this._postura(this.tau),r=A.r; const e=[0,1,2].map(k=>r.p[k]-p[k]),ev=[0,1,2].map(k=>r.v[k]-v[k]);
    // si se queda atrás, la referencia espera
    const sp=Math.hypot(...r.v),at=sp>1?(e[0]*r.v[0]+e[1]*r.v[1]+e[2]*r.v[2])/sp:0; const paso=dt*Math.max(.35,Math.min(1.12,1-at*.30)); this.tau+=paso;
    // el error que persiste (retraso de los motores, resistencia mal estimada) se aprende en ejes del rumbo
    const ru=this._rumbo(this.tau),lr=Math.hypot(ru[0],ru[1]),hr=lr>.15?[ru[0]/lr,ru[1]/lr]:(this.hr||[1,0]),I=this.ie,ki=4,eh=[e[0]*hr[0]+e[1]*hr[1],e[1]*hr[0]-e[0]*hr[1],e[2]]; this.hr=hr; for(let k=0;k<3;k++) I[k]=Math.max(-6,Math.min(6,I[k]*(1-dt*.25)+ki*Math.max(-.6,Math.min(.6,eh[k]))*dt)); const iw=[I[0]*hr[0]-I[1]*hr[1],I[0]*hr[1]+I[1]*hr[0],I[2]];
    const kp=7,kv=4.6; const AL=this._postura(this.tau+.02); let f=[0,1,2].map(k=>AL.f[k]+Math.max(-14,Math.min(14,kp*e[k]))+kv*ev[k]+iw[k]); if(f[2]<-6) f[2]=-6; const l=Math.hypot(...f); if(l<1.5) f=f.map(x=>x*1.5/Math.max(l,.1));
    const qd=this._q(f,this._rumbo(this.tau+.02)); const B=this._postura(this.tau+.036),D=this._postura(Math.max(0,this.tau-.012)); const w0=qmul(qinv(D.q),B.q),sg=w0[3]<0?-1:1; const ff=[0,1,2].map(k=>2*sg*w0[k]/.048);   // el giro que pide la trazada, medio en 48 ms: el mando va sin temblores
    let qe=qmul(qinv(q),qd); if(qe[3]<0) qe=qe.map(x=>-x); const an=2*Math.acos(Math.min(1,qe[3])),se=Math.sqrt(Math.max(1e-9,1-qe[3]*qe[3])); const g=[9.5,9.5,6]; const w=[0,1,2].map(k=>(qe[k]/se*an*g[k]+ff[k]*.9)*57.2958);
    const y=[w[0],w[1],-w[2]].map((x,k)=>palanca(this.f[k],x)); c[0]=1500+512*y[0]; c[1]=1500+512*y[1]; c[3]=1500+512*y[2];
    const z=qrot(q,[0,0,1]),T=Math.max(0,this.m*(f[0]*z[0]+f[1]*z[1]+f[2]*z[2])),vc=v[0]*z[0]+v[1]*z[1]+v[2]*z[2],Tm=s[17]+s[18]+s[19]+s[20]; this.int=Math.max(-.25,Math.min(.25,this.int+(T-Tm)/(this.m*60)*dt*10)); const u=this.gas(T,vc)+this.int*.6+(T-Tm)/(this.m*220); c[2]=988+1024*Math.max(.02,Math.min(1,u)); this.err=Math.hypot(...e); return c;
  }
}
const J_volt=p=>p.b_cells*(p.b_hv?3.95:3.85);
if(typeof module!=='undefined') module.exports={Piloto,Trazada};
