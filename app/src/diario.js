// Diario de vuelos, para entrenar: guarda solo todo lo que se vuela, también lo que no se acaba, con las palancas, y lo saca en un archivo. Tiene su propio almacén: no toca los tiempos ni los fantasmas
'use strict';
const TIPO_DIARIO='Entrenamiento de Pirque GP',DIA_F=8,DIA_I=9,DIA_BLOQUE=1000,DIA_TOPE=400e6;   // por muestra (100 por segundo): tiempo, posición y velocidad en float32 y un hueco; cuaternión, cuatro palancas y armado en int16
class Diario{
  constructor(J){ this.J=J; this.db=null; this.L=[]; this.v=null; this.cola=Promise.resolve(); this.ult=0; }
  async abre(){
    try{ this.db=await new Promise((ok,no)=>{ const r=indexedDB.open('pirque_diario',1); r.onupgradeneeded=()=>{ r.result.createObjectStore('vuelos',{keyPath:'id'}); r.result.createObjectStore('bloques'); }; r.onsuccess=()=>ok(r.result); r.onerror=()=>no(r.error); r.onblocked=()=>no(new Error('almacén ocupado')); }); this.L=(await this._op(['vuelos'],'readonly',s=>s.vuelos.getAll())).sort((a,b)=>a.fecha-b.fecha); }
    catch(e){ console.warn('Sin diario:',e&&e.message); this.db=null; }
    const corta=()=>this._suelta(); addEventListener('pagehide',corta); this.J.on('estado',()=>{ if(this.J.estado==='menu') this.cierra(); else if(this.J.estado==='pausa') this._suelta(); });
  }
  _op(A,modo,f){ return new Promise((ok,no)=>{ const t=this.db.transaction(A,modo),r=f(Object.fromEntries(A.map(a=>[a,t.objectStore(a)]))); t.oncomplete=()=>ok(r&&r.result); t.onerror=t.onabort=()=>no(t.error); }); }
  get si(){ return !!this.db&&this.J.cfg.diario&&!this.J.auto&&!this.J.sinDiario; }
  // cada vez que se vuelve a la salida empieza un vuelo nuevo
  nuevo(){
    this.cierra(); if(!this.si) return; const J=this.J,c=J.cfg,T=J.T;
    this.v={m:{id:Date.now().toString(36)+Math.random().toString(36).slice(2,6),fecha:Date.now(),version:VERSION,pista:c.pista,nombre:T.nombre,propia:c.pistas.some(t=>t.id===c.pista),escala:J.escala,dron:c.dron,pala:J.pala,cam:J.cam,masa:J.masa,vueltas:c.vueltas,cielo:c.cielo,viento:c.viento,bateria:c.bateria,guia:c.guia,fantasma:c.fantasma,sala:!!J.enSala,cambios:copia(c.cambios[c.dron]||{}),pegado:!!c.cli[c.dron],n:0,bloques:0,parc:[],tiempos:[],eventos:[],fin:false,total:null,sacado:false},F:new Float32Array(DIA_BLOQUE*DIA_F),I:new Int16Array(DIA_BLOQUE*DIA_I),k:0,vale:false,tu:-1,tc:0,ch:0,ro:0,arm:false,p:null};
  }
  // después de cada paso de la simulación: c, canales; s, estado; t, tiempo de la simulación
  toma(c,s,t){
    const v=this.v; if(!v) return; const J=this.J,m=v.m,C=J.carrera,ev=(e,x)=>{ if(m.eventos.length<4000) m.eventos.push(x===undefined?[+t.toFixed(3),e]:[+t.toFixed(3),e,x]); };
    if(J.choques!==v.ch){ if(J.choques>v.ch) ev('choque',+s[34].toFixed(1)); v.ch=J.choques; } if(J.roces!==v.ro){ if(J.roces>v.ro) ev('roce',+s[70].toFixed(1)); v.ro=J.roces; }
    const ar=s[42]>.5; if(ar!==v.arm){ v.arm=ar; ev(ar?'arma':'desarma'); }
    if(C.parc.length>m.parc.length){ if(m.t0===undefined) m.t0=C.t0; for(let i=m.parc.length;i<C.parc.length;i++) m.parc.push(C.parc[i]); m.tiempos=C.tiempos.slice(); if(C.fin){ m.fin=true; m.total=C.total; } }
    if(v.p&&Math.hypot(s[0]-v.p[0],s[1]-v.p[1],s[2]-v.p[2])>1) ev('recolocado'); v.p=[s[0],s[1],s[2]];
    if(t-v.tu<.0098) return; v.tu=t; const vel=Math.hypot(s[3],s[4],s[5]); if(!v.vale&&ar&&vel>1.5) v.vale=true;
    const k=v.k++; v.F.set([t,s[0],s[1],s[2],s[3],s[4],s[5],s[34]],k*DIA_F); v.I.set([s[6]*32767,s[7]*32767,s[8]*32767,s[9]*32767,c[0]*10,c[1]*10,c[2]*10,c[3]*10,ar?1:0],k*DIA_I); m.n++; if(v.k===DIA_BLOQUE) this._suelta();
  }
  // manda al disco lo que haya. Un vuelo que no llega a despegar no se guarda
  _suelta(){ const v=this.v; if(!v||!v.k||!this.db) return; if(!v.vale){ if(v.k>=DIA_BLOQUE){ v.m.n-=v.k; v.k=0; v.m.espera=true; } return; }
    const m=v.m,b=m.bloques++,F=v.F.slice(0,v.k*DIA_F).buffer,I=v.I.slice(0,v.k*DIA_I).buffer; v.k=0; if(!this.L.includes(m)) this.L.push(m); const g=copia(m); g.bytes=m.bytes=(m.bytes||0)+F.byteLength+I.byteLength;
    this._en(()=>this._op(['vuelos','bloques'],'readwrite',s=>{ s.vuelos.put(g); s.bloques.put({F,I},[m.id,b]); })); }
  _en(f){ return this.cola=this.cola.then(f).catch(e=>{ console.warn('Diario:',e&&e.message); if(!this.roto&&this.J.emite){ this.roto=true; this.J.emite('diario','No he podido guardar el vuelo en el diario: '+(e&&e.message||e)); } }); }
  cierra(){ const v=this.v; if(!v) return; this._suelta(); this.v=null; if(!v.vale||!v.m.bloques) return; v.m.cerrado=true; const g=copia(v.m); this._en(()=>this._op(['vuelos'],'readwrite',s=>s.vuelos.put(g))); this._en(()=>this._poda()); }
  // si pasa de 400 MB (unas 22 horas de vuelo) se quitan los más viejos que ya se hayan sacado
  async _poda(){ let t=this.L.reduce((a,m)=>a+(m.bytes||0),0); for(const m of this.L.slice()){ if(t<DIA_TOPE) break; if(!m.sacado||m===(this.v&&this.v.m)) continue; await this._op(['vuelos','bloques'],'readwrite',s=>{ s.vuelos.delete(m.id); s.bloques.delete(IDBKeyRange.bound([m.id,0],[m.id,1e9])); }); this.L=this.L.filter(x=>x!==m); t-=m.bytes||0; } }
  get nuevos(){ return this.L.filter(m=>!m.sacado&&m!==(this.v&&this.v.m)); }
  // archivo con los vuelos pedidos: JSON comprimido, con las muestras en base64
  async archivo(L){ await this.cola; const V=[],pistas={}; for(const m of L){ const B=await this._op(['bloques'],'readonly',s=>s.bloques.getAll(IDBKeyRange.bound([m.id,0],[m.id,1e9]))); const une=q=>{ const n=B.reduce((a,b)=>a+b[q].byteLength,0),o=new Uint8Array(n); let i=0; for(const b of B){ o.set(new Uint8Array(b[q]),i); i+=b[q].byteLength; } return aB64(o.buffer); }; V.push({...m,F:une('F'),I:une('I')}); const p=this.J.cfg.pistas.find(t=>t.id===m.pista); if(p) pistas[p.id]=p; }
    return new Response(new Blob([JSON.stringify({tipo:TIPO_DIARIO,v:1,simulador:VERSION,piloto:this.J.cfg.piloto,campos:{F:['t','x','y','z','vx','vy','vz','g'],I:['qx','qy','qz','qw','alabeo','cabeceo','gas','guinada','armado']},pistas,vuelos:V})]).stream().pipeThrough(new CompressionStream('gzip'))).blob(); }
  async saca(todos){ const L=todos?this.L.filter(m=>m!==(this.v&&this.v.m)):this.nuevos; if(!L.length) return 0; const b=await this.archivo(L),d=new Date(),z=n=>String(n).padStart(2,'0'),u=URL.createObjectURL(b); h('a',{href:u,download:`Pirque GP - entrenamiento ${d.getFullYear()}-${z(d.getMonth()+1)}-${z(d.getDate())} ${z(d.getHours())}${z(d.getMinutes())}.json.gz`}).click(); setTimeout(()=>URL.revokeObjectURL(u),60000);
    for(const m of L) m.sacado=true; await this._en(()=>this._op(['vuelos'],'readwrite',s=>{ L.forEach(m=>s.vuelos.put(copia(m))); })); return L.length; }
}
if(typeof module!=='undefined') module.exports={Diario};
