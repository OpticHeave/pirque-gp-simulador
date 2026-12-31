// Modelos de los cuatro drones y de sus palas (assets/drones.bin, hechos por env/drones/modelos.py con los STL y planos de cada uno).
// Ejes del cuerpo: x delante, y izquierda, z arriba; metros, con el origen en el centro de gravedad.
'use strict';
// lo que toca el suelo cuando está posado: media batería (largo, ancho) y su centro, en metros
const APOYO={FOX:[.031,.015,.0014],STB5:[.038,.019,-.002],TT:[.031,.015,-.0086],TTHD:[.033,.0125,.003]};
// vértice guardado, 22 bytes: pos i16x3 (5 µm) · uv i16x2 (0,01 mm) · normal i8x3 · material u8 · tangente i8x3 · luz ambiente u8 · tinte u8x3 · relleno
function mallaDron(b,h,espejo=false){
  const n=h.nv,D=new DataView(b.buffer,b.byteOffset+h.v,n*22),o=new ArrayBuffer(n*32),f=new Float32Array(o),i8=new Int8Array(o),u8=new Uint8Array(o),e=espejo?-1:1;
  for(let k=0;k<n;k++){ const s=k*22,p=k*32,q=k*8; f[q]=D.getInt16(s,true)*5e-6; f[q+1]=D.getInt16(s+2,true)*5e-6*e; f[q+2]=D.getInt16(s+4,true)*5e-6; f[q+5]=D.getInt16(s+6,true)*.01; f[q+6]=D.getInt16(s+8,true)*.01;
    i8[p+12]=D.getInt8(s+10); i8[p+13]=D.getInt8(s+11)*e; i8[p+14]=D.getInt8(s+12); i8[p+15]=0; i8[p+16]=D.getInt8(s+14); i8[p+17]=D.getInt8(s+15)*e; i8[p+18]=D.getInt8(s+16); i8[p+19]=D.getUint8(s+17)>>1; u8[p+28]=D.getUint8(s+18); u8[p+29]=D.getUint8(s+19); u8[p+30]=D.getUint8(s+20); u8[p+31]=D.getUint8(s+13); }
  const x=new Uint32Array(b.buffer.slice(b.byteOffset+h.i,b.byteOffset+h.i+h.ni*4)); if(espejo) for(let k=0;k<x.length;k+=3){ const t=x[k+1]; x[k+1]=x[k+2]; x[k+2]=t; } return {v:u8,i:x,n};
}
// disco de radio 1 para las hélices girando; uv en radios
function mallaDisco(){ const M=new Malla(),N=40; M.v(0,0,0,0,0,1,1,0,0,0,0,MAT.pala,[1,1,1]); for(let i=0;i<N;i++){ const a=2*Math.PI*i/N,r=1/Math.cos(Math.PI/N),x=r*Math.cos(a),y=r*Math.sin(a); M.v(x,y,0,0,0,1,1,0,0,x,y,MAT.pala,[1,1,1]); M.idx.push(0,1+i,1+(i+1)%N); } return M.fin(); }
// versión sencilla de un modelo, para verlo de lejos: los vértices del mismo material que caen en la misma celda se funden en uno
function aligera(m,c){ const F=new Float32Array(m.v.buffer),K=new Map(),r=new Uint32Array(m.n),U=[]; for(let k=0;k<m.n;k++){ const q=k*8,z=(((Math.round(F[q]/c)+512)*1024+Math.round(F[q+1]/c)+512)*1024+Math.round(F[q+2]/c)+512)*64+m.v[k*32+31]; let j=K.get(z); if(j===undefined){ j=U.length; K.set(z,j); U.push(k); } r[k]=j; }
  const v=new Uint8Array(U.length*32),x=[]; U.forEach((k,j)=>v.set(m.v.subarray(k*32,k*32+32),j*32)); for(let t=0;t<m.i.length;t+=3){ const a=r[m.i[t]],b=r[m.i[t+1]],d=r[m.i[t+2]]; if(a!==b&&b!==d&&a!==d) x.push(a,b,d); } return {v,i:new Uint32Array(x),n:U.length}; }
class Modelos{
  constructor(pk,motor){ const H=pk.json('drones.json'),b=pk.get('drones.bin'); this.h={}; this.ix={}; this.dv=[]; const pon=(k,m)=>{ this.ix[k]=this.dv.length; this.dv.push({v:motor._buf(m.v,motor.B.VERTEX),i:motor._buf(m.i,motor.B.INDEX),n:m.i.length}); };
    for(const h of H){ this.h[h.id]=h; if(DRONES[h.id]){ const m=mallaDron(b,h); pon(h.id,m); pon(h.id+'~',aligera(m,.007)); } else { const m=mallaDron(b,h); pon(h.id+'+',m); pon(h.id+'-',mallaDron(b,h,true)); for(let k=0;k<m.n;k++) if(m.v[k*32+31]===MAT.pala){ h.color=[0,1,2].map(q=>(m.v[k*32+28+q]/255)**2); break; } } } pon('disco',mallaDisco()); { const M=new Malla(); parrilla(M,0,0,0,.05); pon('moqueta',M.fin()); } }
  // altura del centro de gravedad cuando está posado
  pata(k){ return -this.h[k].caja[0][2]/1000; }
  _motores(k,p,q){ const h=this.h[k],z=h.plano/1000; return [[1,1],[1,-1],[-1,1],[-1,-1]].map(([sx,sy])=>{ const d=qrot(q,[sx*h.motor[0]/1000,sy*h.motor[1]/1000,z]); return [[p[0]+d[0],p[1]+d[1],p[2]+d[2]],sx*sy>0?'+':'-']; }); }
  // cuerpo con sus cuatro palas puestas
  entero(k,pala,p,q){ const F=[.35,2.05,1.25,2.75]; return [{p,q,m:this.ix[k]},...this._motores(k,p,q).map(([c,g],i)=>({p:c,q:qmul(q,[0,0,Math.sin(F[i]/2),Math.cos(F[i]/2)]),m:this.ix[pala+g]}))]; }
  // el dron de otro piloto de la sala: de cerca, entero; de lejos, el sencillo. Con las hélices girando, discos. Detrás lleva una luz de su color, como en las carreras de verdad
  rival(k,pala,p,q,lejos,gira,luz){ const so=[{p,q,m:this.ix[lejos?k+'~':k]}],d=qrot(q,[-DRONES[k].p.arm_x*.8,0,.014]),fa=[{p:[p[0]+d[0],p[1]+d[1],p[2]+d[2]],q,m:this.ix.disco,c:[...luz,1],t:'led'}]; if(!gira) return {so:lejos?so:this.entero(k,pala,p,q),fa}; const R=PALAS[pala].p.p_d/2; return {so,fa:this._motores(k,p,q).map(([c])=>({p:c,q,s:R,m:this.ix.disco,c:[...this.h[pala].color,.92],t:'disco'})).concat(fa)}; }
  // el mismo dron volando, para el fantasma: cuerpo y cuatro discos
  espectro(k,pala,p,q,color,al){ const R=PALAS[pala].p.p_d/2; return [{p,q,m:this.ix[k],c:[...color,al],t:'dron'},...this._motores(k,p,q).map(([c])=>({p:c,q,s:R,m:this.ix.disco,c:[...this.h[pala].color,al],t:'disco'}))]; }
}
if(typeof module!=='undefined') module.exports={mallaDron,mallaDisco,Modelos,APOYO};
