// Ruido del enlace de vídeo HDZero (opción de «Ajustes › Imagen»)
// La imagen viaja en bloques de 8 × 8 puntos, 90 veces por segundo, y de arriba abajo. Cuando la señal se hunde un instante, los bloques de esas filas llegan con unos
// pocos coeficientes cambiados: rayas, damas y manchas de color que duran un fotograma. Todo está medido en un DVR de Pirque (20-09-26, 62 s de vuelo): tamaño de los
// bloques, qué coeficientes se rompen, cuánto, y cada cuánto pasa. Lo que decide dónde y cuándo es la señal: la distancia a los pilotos, los árboles que quedan en
// medio, la postura del dron y los rebotes, que al volar deprisa la suben y la bajan cientos de veces por segundo.
'use strict';
const FILAS=68,TCUADRO=1/90,LONDA=.0517;               // filas de bloques, duración de un fotograma del enlace y longitud de onda a 5,8 GHz
class Enlace{
  // arboles: [{x,y,R,H,seco}] · gafas: dónde está el piloto
  constructor(arboles,gafas){
    let s=20260920; const az=()=>{ s=(s*1664525+1013904223)>>>0; return s/4294967296; }; this.g=[gafas[0],gafas[1],gafas[2]+.15]; this.f=new Float32Array(FILAS); this.m=30; this.grano=0; this.sem=1;
    this.A=arboles.filter(a=>Math.hypot(a.x-gafas[0],a.y-gafas[1])<190); this.reb=[0,1].map(()=>Array.from({length:9},()=>{ const a=az()*2*Math.PI,z=(az()-.35)*.7,h=Math.sqrt(1-z*z); return [h*Math.cos(a),h*Math.sin(a),z,az()*2*Math.PI,.5+az()]; }));
    for(const R of this.reb){ const e=Math.sqrt(R.reduce((q,r)=>q+r[4]*r[4],0)); R.forEach(r=>{ r[4]/=e; }); }
    this.som=Array.from({length:10},()=>{ const a=az()*2*Math.PI,k=.5+az()*1.3; return [k*Math.cos(a),k*Math.sin(a),(az()-.5)*1.2,az()*2*Math.PI]; });
    this.fin=Array.from({length:12},()=>{ const a=az()*2*Math.PI,k=2.5+az()*5; return [k*Math.cos(a),k*Math.sin(a),(az()-.5)*6,az()*2*Math.PI]; });
  }
  // lo que quitan los árboles que quedan entre el dron y las gafas, en dB
  _hojas(p){ const g=this.g,dx=g[0]-p[0],dy=g[1]-p[1],dz=g[2]-p[2],L=Math.hypot(dx,dy)||1e-6,ux=dx/L,uy=dy/L; let s=0; for(const a of this.A){ const ax=a.x-p[0],ay=a.y-p[1],t=ax*ux+ay*uy; if(t<-a.R||t>L+a.R) continue; const b=Math.abs(ax*uy-ay*ux); if(b>=a.R) continue; const c=Math.sqrt(a.R*a.R-b*b),t0=Math.max(0,t-c),t1=Math.min(L,t+c); if(t1<=t0) continue; const z=p[2]+dz*((t0+t1)/2)/L; if(z>a.H||z<a.H*.18) continue; s+=(t1-t0)*(a.seco?.35:1)*AJ.hoja; if(s>AJ.arbol) return AJ.arbol; } return s; }
  // margen medio de señal, en dB, sin los rebotes: distancia, antena, cuerpo del dron, sombras del terreno y árboles
  medio(p,q){ const g=this.g,d=[g[0]-p[0],g[1]-p[1],g[2]-p[2]],L=Math.max(3,Math.hypot(...d)),b=qrot(qinv(q),d.map(v=>v/L)); let m=AJ.base-20*Math.log10(L/10); const e=b[0]*-.5+b[2]*.866;   // antena detrás, echada 30 grados
    m+=10*Math.log10(Math.max(.06,1-e*e)); const c=b[0]*.55-b[2]*.835; m-=AJ.cuerpo*Math.max(0,Math.min(1,(c-.15)/.6)); let s=0; for(const k of this.som) s+=Math.sin(k[0]*p[0]+k[1]*p[1]+k[2]*p[2]+k[3]); m+=AJ.sombra*s/Math.sqrt(5);
    let w=0; for(const k of this.fin) w+=Math.sin(k[0]*p[0]+k[1]*p[1]+k[2]*p[2]+k[3]); m-=AJ.fino*Math.max(0,w/Math.sqrt(6)-AJ.raro);   // lo estrecho que se cruza un instante: postes, banderas, ramas, gente
    return m-this._hojas(p); }
  // p, v, q: posición, velocidad y postura del dron cuando acaba de llegar el fotograma. Deja en this.f la parte de los bloques que llega mal en cada fila
  cuadro(p,v,q){ this.sem=(this.sem+1)%65536; const m=this.medio(p,q),k=2*Math.PI/LONDA,g=this.g,d=[g[0]-p[0],g[1]-p[1],g[2]-p[2]],L=Math.hypot(...d)||1,u=d.map(x=>x/L),r0=AJ.base-20*Math.log10(Math.max(3,L)/10)-AJ.rebote; this.m=m; const F=this.f; let tot=0;
    const al=10**(m/20),ar=10**(r0/20); 
    for(let i=0;i<FILAS;i++){ const t=-TCUADRO*(1-(i+.5)/FILAS),x=p[0]+v[0]*t,y=p[1]+v[1]*t,z=p[2]+v[2]*t; let mj=0; for(const R of this.reb){ let a=al*Math.cos(k*(x*u[0]+y*u[1]+z*u[2])),b=al*Math.sin(k*(x*u[0]+y*u[1]+z*u[2])); for(const r of R){ const f=k*(x*r[0]+y*r[1]+z*r[2])+r[3]; a+=ar*r[4]*Math.cos(f); b+=ar*r[4]*Math.sin(f); } mj=Math.max(mj,a*a+b*b); }
      const s=10*Math.log10(mj+1e-9),e=.55/(1+Math.exp((s-AJ.umbral)/AJ.pend)); F[i]=e<.002?0:e; tot+=F[i]; }
    this.grano=.020*Math.max(0,Math.min(1,(16-m)/16)); return tot/FILAS; }
}
const AJ={base:31,arbol:15,hoja:2,cuerpo:9,sombra:4.3,rebote:15.5,fino:30,raro:1.6,umbral:0,pend:.8};   // ajustado para que en tres vueltas de Pirque GP salga lo mismo que en el DVR (test/enlace.cjs)
if(typeof module!=='undefined') module.exports={Enlace,AJ,FILAS};
