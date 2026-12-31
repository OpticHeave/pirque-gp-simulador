// Tiempos y fantasmas: se guardan en IndexedDB (dentro del perfil del propio simulador)
'use strict';

// Trayectoria grabada: 50 muestras por segundo de posición (3 x float32) y giro (4 x int16)
class Rastro{
  constructor(dt=.02){ this.dt=dt; this.t0=0; this.n=0; this.cap=4096; this.P=new Float32Array(this.cap*3); this.Q=new Int16Array(this.cap*4); }
  mete(p,q){
    if(this.n===this.cap){ this.cap*=2; const P=new Float32Array(this.cap*3),Q=new Int16Array(this.cap*4); P.set(this.P); Q.set(this.Q); this.P=P; this.Q=Q; }
    const i=this.n++; this.P.set([p[0],p[1],p[2]],i*3); this.Q.set([q[0]*32767,q[1]*32767,q[2]*32767,q[3]*32767],i*4);
  }
  get dura(){ return this.t0+(this.n-1)*this.dt; }
  // postura en el instante t (segundos desde la salida); null fuera del recorrido
  en(t){
    const x=(t-this.t0)/this.dt; if(!(x>=0)||x>this.n-1||this.n<2) return null;
    const i=Math.min(this.n-2,Math.floor(x)),f=x-i,P=this.P,Q=this.Q,a=i*3,b=i*4;
    let s=0; for(let k=0;k<4;k++) s+=Q[b+k]*Q[b+4+k]; s=s<0?-1:1;
    const q=[0,1,2,3].map(k=>Q[b+k]*(1-f)+s*Q[b+4+k]*f),l=Math.hypot(...q)||1;
    return {p:[0,1,2].map(k=>P[a+k]*(1-f)+P[a+3+k]*f),q:q.map(v=>v/l)};
  }
  // trozo entre dos instantes, con el tiempo puesto a cero
  trozo(a,b){ const r=new Rastro(this.dt),i0=Math.max(0,Math.floor((a-this.t0)/this.dt)),i1=Math.min(this.n-1,Math.ceil((b-this.t0)/this.dt)); r.t0=this.t0+i0*this.dt-a; r.n=i1-i0+1; r.cap=r.n; r.P=this.P.slice(i0*3,(i1+1)*3); r.Q=this.Q.slice(i0*4,(i1+1)*4); return r; }
  guarda(){ return {dt:this.dt,t0:this.t0,n:this.n,P:this.P.slice(0,this.n*3).buffer,Q:this.Q.slice(0,this.n*4).buffer}; }
  static lee(o){ const r=new Rastro(o.dt); r.t0=o.t0; r.n=r.cap=o.n; r.P=new Float32Array(o.P); r.Q=new Int16Array(o.Q); return r; }
}

const TIPO_MARCA='Tiempo de Pirque GP',aB64=b=>{ const u=new Uint8Array(b); let s=''; for(let i=0;i<u.length;i+=32768) s+=String.fromCharCode(...u.subarray(i,i+32768)); return btoa(s); },deB64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer;
class Marcas{
  constructor(){ this.L=[]; this.db=null; }
  async abre(){
    try{ this.db=await new Promise((ok,no)=>{ const r=indexedDB.open('pirque',1); r.onupgradeneeded=()=>{ r.result.createObjectStore('carreras',{keyPath:'id'}); r.result.createObjectStore('rastros'); }; r.onsuccess=()=>ok(r.result); r.onerror=()=>no(r.error); });
      this.L=await this._op('carreras','readonly',s=>s.getAll()); }
    catch(e){ console.warn('Sin almacén de tiempos:',e&&e.message); this.db=null; this.R=new Map(); }
  }
  _op(alm,modo,f){ return new Promise((ok,no)=>{ const t=this.db.transaction(alm,modo),r=f(t.objectStore(alm)); t.oncomplete=()=>ok(r&&r.result); t.onerror=()=>no(t.error); }); }
  // las marcas solo se comparan con la misma pista, número de vueltas y tamaño de puerta
  static clave(c){ return `${c.pista}|${c.escala}`; }
  async mete(c,rastro){
    c.id=Date.now().toString(36)+Math.random().toString(36).slice(2,6); c.fecha=Date.now(); this.L.push(c);
    if(this.db){ await this._op('carreras','readwrite',s=>s.put(c)); await this._op('rastros','readwrite',s=>s.put(rastro.guarda(),c.id)); } else this.R.set(c.id,rastro);
    await this._poda(c); return c;
  }
  // se conservan todos los tiempos; los fantasmas, solo de las 12 mejores carreras y las 12 mejores vueltas de cada pista y dron
  async _poda(c){
    const L=this.L.filter(x=>!x.ajeno&&Marcas.clave(x)===Marcas.clave(c)&&x.dron===c.dron),ok=new Set();
    for(const v of new Set(L.map(x=>x.vueltas))) L.filter(x=>x.vueltas===v).sort((a,b)=>a.total-b.total).slice(0,12).forEach(x=>ok.add(x.id));
    L.slice().sort((a,b)=>a.mejor-b.mejor).slice(0,12).forEach(x=>ok.add(x.id)); L.slice(-3).forEach(x=>ok.add(x.id));
    for(const x of L) if(!ok.has(x.id)&&!x.sinRastro){ x.sinRastro=true; if(this.db){ await this._op('rastros','readwrite',s=>s.delete(x.id)); await this._op('carreras','readwrite',s=>s.put(x)); } else this.R.delete(x.id); }
  }
  async rastro(id){ if(!this.db) return this.R.get(id)||null; const o=await this._op('rastros','readonly',s=>s.get(id)); return o?Rastro.lee(o):null; }
  async quita(id){ this.L=this.L.filter(x=>x.id!==id); if(this.db){ await this._op('carreras','readwrite',s=>s.delete(id)); await this._op('rastros','readwrite',s=>s.delete(id)); } }
  // un tiempo con su fantasma, en un archivo para mandárselo a otro piloto; «pista», solo si no es de las de serie
  async exporta(id,pista){ const c=this.L.find(x=>x.id===id),r=c&&await this.rastro(id); if(!r) return null; const g=r.guarda(); return {tipo:TIPO_MARCA,v:1,marca:c,pista,rastro:{dt:g.dt,t0:g.t0,n:g.n,P:aB64(g.P),Q:aB64(g.Q)}}; }
  // viene de fuera, así que se comprueba todo antes de guardarlo
  async importa(o){
    const m=o&&o.marca,r=o&&o.rastro,num=(x,a,b)=>{ if(typeof x!=='number'||!(x>=a&&x<=b)) throw new Error('el archivo está dañado'); return x; },txt=(x,n)=>String(x??'').slice(0,n); if(!m||!r||o.tipo!==TIPO_MARCA) throw new Error('no es un tiempo de este simulador'); if(!DRONES[m.dron]) throw new Error('es de un dron que aquí no está');
    const n=num(r.n,2,60*60*50),P=deB64(r.P),Q=deB64(r.Q); if(!Number.isInteger(n)||P.byteLength!==n*12||Q.byteLength!==n*8||new Float32Array(P).some(x=>!(Math.abs(x)<2000))) throw new Error('el archivo está dañado');
    const lista=(L,k)=>{ if(!Array.isArray(L)||L.length>k) throw new Error('el archivo está dañado'); return L.map(x=>num(x,0,36000)); }; const c={id:txt(m.id,24).replace(/[^\w]/g,''),fecha:num(m.fecha,0,1e14),pista:txt(m.pista,40),nombre:txt(m.nombre,60),vueltas:num(m.vueltas,1,99),escala:num(m.escala,.2,5),piloto:txt(m.piloto,18)||'Sin nombre',dron:m.dron,pala:PALAS[m.pala]?m.pala:'',cam:num(m.cam||0,0,90),masa:num(m.masa||0,0,5000),cielo:txt(m.cielo,8),viento:num(m.viento||0,0,20),bateria:txt(m.bateria,12),total:num(m.total,.1,36000),mejor:num(m.mejor,.1,36000),tiempos:lista(m.tiempos,99),parc:lista(m.parc,9999),vmax:num(m.vmax||0,0,200),choques:num(m.choques||0,0,1e6),roces:num(m.roces||0,0,1e6),ajeno:true};
    const ya=this.L.find(x=>x.id===c.id); if(ya) return ya; const R=Rastro.lee({dt:num(r.dt,.001,1),t0:num(r.t0,-60,60),n,P,Q}); this.L.push(c); if(this.db){ await this._op('carreras','readwrite',s=>s.put(c)); await this._op('rastros','readwrite',s=>s.put(R.guarda(),c.id)); } else this.R.set(c.id,R); return c;
  }
  // f: {pista,escala,vueltas,dron}; por: 'total' o 'mejor'
  tabla(f,por='total'){ return this.L.filter(x=>x.pista===f.pista&&x.escala===f.escala&&(por==='mejor'||x.vueltas===f.vueltas)&&(!f.dron||x.dron===f.dron)).sort((a,b)=>a[por]-b[por]||a.fecha-b.fecha); }
}

const mmss=(t,d=3)=>{ if(t===null||t===undefined||!isFinite(t)) return '–'; const s=t<0?'−':''; t=Math.abs(t); const k=10**d,x=Math.round(t*k),m=Math.floor(x/(60*k)),r=(x-m*60*k)/k; return s+(m?m+':'+r.toFixed(d).padStart(d+3,'0'):r.toFixed(d)).replace('.',','); };
if(typeof module!=='undefined') module.exports={Rastro,Marcas,mmss};
