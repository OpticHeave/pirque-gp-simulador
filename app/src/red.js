// En línea, primera parte: cómo se encuentran y se conectan los ordenadores de una sala
// No hay servidor propio ni cuentas. Los que escriben el mismo código se encuentran a través de varios servicios públicos de mensajes a la vez (basta con que funcione
// uno), que solo ven texto cifrado con una clave que sale del código. Desde ahí se conectan directamente unos con otros (WebRTC) y todo lo del vuelo va por esa conexión.
// Si dos no consiguen verse entre sí, un tercero de la sala les pasa los mensajes.
'use strict';
const RED_V=1;                                          // versión del protocolo: los que no la comparten no se entienden
const CORREOS={
  mqtt:['wss://broker.emqx.io:8084/mqtt','wss://broker.hivemq.com:8884/mqtt','wss://test.mosquitto.org:8081/mqtt'],
  nostr:['wss://relay.primal.net','wss://relay.snort.social','wss://relay.nostr.net','wss://relay.ditto.pub','wss://nostr.data.haus'],
  hielo:[{urls:'stun:stun.l.google.com:19302'},{urls:'stun:stun.cloudflare.com:3478'}]};
const _te=new TextEncoder(),_td=new TextDecoder(),hexa=b=>Array.from(new Uint8Array(b),x=>x.toString(16).padStart(2,'0')).join(''),deHexa=s=>Uint8Array.from(s.match(/../g)||[],x=>parseInt(x,16)),alAzar=n=>crypto.getRandomValues(new Uint8Array(n));
const a64=u=>{ let s=''; for(let i=0;i<u.length;i+=32768) s+=String.fromCharCode(...u.subarray(i,i+32768)); return btoa(s); },de64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),sha=async b=>new Uint8Array(await crypto.subtle.digest('SHA-256',b)),une=(...a)=>{ const o=new Uint8Array(a.reduce((s,x)=>s+x.length,0)); let i=0; for(const x of a){ o.set(x,i); i+=x.length; } return o; };

// ---------------------------------------------------------------- código de la sala
const LETRAS='ABCDEFGHJKMNPQRSTUVWXYZ23456789';           // sin las que se confunden: I, L, O, 0 y 1
const codigoNuevo=()=>{ let s=''; while(s.length<6){ const b=alAzar(1)[0]; if(b<248) s+=LETRAS[b%31]; } return s; };
const codigoLimpio=s=>String(s||'').toUpperCase().normalize('NFD').replace(/[^A-Z0-9]/g,'').slice(0,16);
// del código salen el buzón común y la clave: quien mire los servicios públicos no puede saber ni el código ni lo que se dice
async function llavesSala(codigo){ const k=await crypto.subtle.importKey('raw',_te.encode(codigo),'PBKDF2',false,['deriveBits']),b=new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:_te.encode('pirque-gp/sala/1'),iterations:200000},k,384)); return {tema:hexa(b.slice(0,16)),clave:await crypto.subtle.importKey('raw',b.slice(16),'AES-GCM',false,['encrypt','decrypt'])}; }

// ---------------------------------------------------------------- firma que piden los servicios Nostr (BIP-340, con una llave de usar y tirar)
const SP=(1n<<256n)-(1n<<32n)-977n,SN=0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141n,SG=[0x79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798n,0x483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8n];
const _m=(a,m=SP)=>{ const r=a%m; return r<0n?r+m:r; },aN=b=>BigInt('0x'+hexa(b)),deN=n=>deHexa(n.toString(16).padStart(64,'0'));
function _inv(a,m=SP){ let r0=m,r1=_m(a,m),t0=0n,t1=1n; while(r1){ const q=r0/r1; [r0,r1]=[r1,r0-q*r1]; [t0,t1]=[t1,t0-q*t1]; } return _m(t0,m); }
function porG(k){ let X=SG[0],Y=SG[1],Z=1n; const b=k.toString(2); for(let i=1;i<b.length;i++){ { const A=_m(X*X),B=_m(Y*Y),C=_m(B*B),D=_m(2n*(_m((X+B)*(X+B))-A-C)),E=3n*A,X3=_m(E*E-2n*D); Z=_m(2n*Y*Z); Y=_m(E*(D-X3)-8n*C); X=X3; }
    if(b[i]==='1'){ const W=_m(Z*Z),H=_m(SG[0]*W-X),S=_m(SG[1]*Z*W),HH=_m(H*H),I=4n*HH,J=_m(H*I),r=_m(2n*(S-Y)),V=_m(X*I),X3=_m(r*r-J-2n*V); Z=_m((Z+H)*(Z+H)-W-HH); Y=_m(r*(V-X3)-2n*Y*J); X=X3; } }
  const z=_inv(Z),z2=_m(z*z); return [_m(X*z2),_m(Y*z2*z)]; }
const _marca=async(t,...b)=>{ const h=await sha(_te.encode(t)); return sha(une(h,h,...b)); };
class Firma{
  constructor(sec){ const d=aN(sec||alAzar(32))%SN||1n,P=porG(d); this.d=P[1]&1n?SN-d:d; this.x=deN(P[0]); this.pub=hexa(this.x); }
  async firma(m,az=alAzar(32)){ const a=await _marca('BIP0340/aux',az),t=deN(this.d).map((v,i)=>v^a[i]); let k=aN(await _marca('BIP0340/nonce',t,this.x,m))%SN; const R=porG(k); if(R[1]&1n) k=SN-k; const r=deN(R[0]),e=aN(await _marca('BIP0340/challenge',r,this.x,m))%SN; return hexa(une(r,deN(_m(k+e*this.d,SN)))); }
  async suceso(kind,tags,content){ const f=Math.floor(Date.now()/1000),id=await sha(_te.encode(JSON.stringify([0,this.pub,f,kind,tags,content]))); return {id:hexa(id),pubkey:this.pub,created_at:f,kind,tags,content,sig:await this.firma(id)}; }
}

// ---------------------------------------------------------------- buzones públicos
class Buzon{
  constructor(url,C){ this.url=url; this.C=C; this.ok=false; this.n=0; this._abre(); }
  _abre(){ if(this.fin) return; let w; try{ w=this.w=new WebSocket(this.url,this.sub); }catch(e){ return this._cae(); } w.binaryType='arraybuffer'; const t=setTimeout(()=>{ if(!this.ok) w.close(); },9000); w.onopen=()=>{ try{ this.saluda(); }catch(e){} }; w.onmessage=e=>{ try{ this.lee(e.data); }catch(x){} }; w.onclose=()=>{ clearTimeout(t); if(this.w===w) this._cae(); }; }
  _cae(){ const o=this.ok; this.ok=false; clearInterval(this.pul); if(o) this.C.cambia(); if(!this.fin) this.re=setTimeout(()=>this._abre(),[2500,8000,20000,60000][Math.min(3,this.n++)]); }
  listo(){ if(!this.ok){ this.ok=true; this.n=0; this.C.cambia(); } }
  cierra(){ this.fin=true; clearTimeout(this.re); clearInterval(this.pul); try{ this.w.close(); }catch(e){} }
}
class BuzonMqtt extends Buzon{
  get sub(){ return 'mqtt'; }
  _p(tipo,...b){ const c=une(...b); let n=c.length; const l=[tipo]; do{ const r=n&127; n>>=7; l.push(n?r|128:r); }while(n); this.w.send(une(new Uint8Array(l),c)); }
  _s(t){ const b=_te.encode(t); return une(new Uint8Array([b.length>>8,b.length&255]),b); }
  saluda(){ this.b=new Uint8Array(0); this._p(0x10,this._s('MQTT'),new Uint8Array([4,2,0,60]),this._s('p'+hexa(alAzar(9)))); this.pul=setInterval(()=>{ try{ this._p(0xc0); }catch(e){} },30000); }
  lee(d){ this.b=une(this.b,new Uint8Array(d)); if(this.b.length>400000) return this.w.close(); for(;;){ const b=this.b; let n=0,m=1,i=1; for(;;){ if(i>=b.length) return; const x=b[i++]; n+=(x&127)*m; m*=128; if(!(x&128)) break; if(i>5) return this.w.close(); } if(b.length<i+n) return; const c=b.subarray(i,i+n),t=b[0]>>4; this.b=b.slice(i+n);
      if(t===2){ if(c[1]) return this.w.close(); this._p(0x82,new Uint8Array([0,1]),this._s('pirquegp/'+this.C.tema),new Uint8Array([0])); } else if(t===9) this.listo(); else if(t===3){ const l=c[0]*256+c[1]; this.C.llega(_td.decode(c.subarray(2+l+((b[0]>>1&3)?2:0)))); } } }
  manda(t){ this._p(0x30,this._s('pirquegp/'+this.C.tema),_te.encode(t)); }
}
class BuzonNostr extends Buzon{
  get sub(){ return []; }
  saluda(){ this.w.send(JSON.stringify(['REQ','s'+hexa(alAzar(5)),{kinds:[this.C.clase],'#x':[this.C.tema],since:Math.floor(Date.now()/1000)-20}])); this.t0=setTimeout(()=>this.listo(),700); }
  lee(d){ const m=JSON.parse(d); if(m[0]==='EVENT'&&m[2]) this.C.llega(m[2].content); else if(m[0]==='EOSE') this.listo(); else if(m[0]==='CLOSED'||m[0]==='AUTH'&&!this.ok) { clearTimeout(this.t0); if(m[0]==='CLOSED') this.w.close(); } else if(m[0]==='OK'&&m[2]===false) this.mal=String(m[3]||'').slice(0,80); }
  manda(t,ev){ this.w.send(JSON.stringify(['EVENT',ev])); }
}
// Reparte cada mensaje por todos los buzones y entrega una sola vez el que llega repetido
class Cartero{
  constructor(ll,yo,llega,cambia){ this.tema=ll.tema; this.clave=ll.clave; this.yo=yo; this.ent=llega; this.cambia=cambia||(()=>{}); this.clase=20000+parseInt(ll.tema.slice(0,6),16)%10000; this.vi=new Set(); this.f=new Firma(); const C=window.RED_PRUEBA||CORREOS; this.L=[...(C.mqtt||[]).map(u=>new BuzonMqtt(u,this)),...(C.nostr||[]).map(u=>new BuzonNostr(u,this))]; }
  get vivos(){ return this.L.reduce((n,b)=>n+(b.ok?1:0),0); }
  async manda(o){ const iv=alAzar(12),c=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv},this.clave,_te.encode(JSON.stringify({...o,de:this.yo})))),t=a64(une(iv,c)); this._ve(t); let ev=null; for(const b of this.L) if(b.ok) try{ if(b instanceof BuzonNostr) ev=ev||await this.f.suceso(this.clase,[['x',this.tema]],t); b.manda(t,ev); }catch(e){} }
  _ve(t){ const k=t.slice(0,32); if(this.vi.has(k)) return true; this.vi.add(k); if(this.vi.size>600) this.vi.delete(this.vi.values().next().value); return false; }
  async llega(t){ if(typeof t!=='string'||t.length<40||t.length>40000||this._ve(t)) return; try{ const b=de64(t),o=JSON.parse(_td.decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:b.subarray(0,12)},this.clave,b.subarray(12)))); if(o&&ID_RED.test(o.de)&&o.de!==this.yo) this.ent(o); }catch(e){} }
  cierra(){ this.L.forEach(b=>b.cierra()); }
}
const ID_RED=/^[0-9a-f]{16}$/;

// ---------------------------------------------------------------- conexión directa con otro ordenador
class Par{
  constructor(R,id,ses,ofrece){ this.R=R; this.id=id; this.ses=ses; this.ofrece=ofrece; this.t=performance.now(); this.ok=false; this.rtt=null; this.hi=[]; const C=window.RED_PRUEBA||CORREOS,pc=this.pc=new RTCPeerConnection({iceServers:[...(C.hielo||[]),...(window.TURN?[].concat(TURN):[])]});
    this.ev=pc.createDataChannel('ev',{negotiated:true,id:0}); this.ps=pc.createDataChannel('ps',{negotiated:true,id:1,ordered:false,maxRetransmits:0}); this.ps.binaryType='arraybuffer'; this.ev.onopen=this.ps.onopen=()=>{ if(!this.ok&&this.ev.readyState==='open'&&this.ps.readyState==='open'&&!this.fin){ this.ok=true; this.tOk=performance.now(); this.R._sube(this); } };
    this.ev.onmessage=e=>{ this.vivo=performance.now(); if(typeof e.data==='string'&&e.data.length<70000) this.R._ev(this,e.data); }; this.ps.onmessage=e=>{ this.vivo=performance.now(); if(e.data instanceof ArrayBuffer&&e.data.byteLength<400) this.R._ps(this,e.data); }; this.ev.onclose=()=>this.cierra();
    pc.onicecandidate=e=>{ if(e.candidate&&this.dicho) this._hielo(e.candidate); }; pc.onconnectionstatechange=()=>{ const s=pc.connectionState; if(s==='failed') this.cierra(); else this.mal=s==='disconnected'?performance.now():0; }; }
  _hielo(c){ this.hi.push({c:c.candidate,m:c.sdpMid,l:c.sdpMLineIndex}); clearTimeout(this.th); this.th=setTimeout(()=>{ this.R._dice(this.id,{t:'hielo',ses:this.ses,h:this.hi.splice(0)}); },150); }
  // espera a tener los caminos por los que se le puede llegar, sin pasar de 1,5 s: los que lleguen después se mandan aparte
  async _reune(){ const pc=this.pc; await new Promise(ok=>{ const fin=()=>{ if(pc.iceGatheringState==='complete') ok(); }; pc.addEventListener('icegatheringstatechange',fin); fin(); setTimeout(ok,1500); }); this.dicho=true; return pc.localDescription&&pc.localDescription.sdp; }
  async invita(){ await this.pc.setLocalDescription(); const s=await this._reune(); if(!this.fin) this.R._dice(this.id,{t:'oferta',ses:this.ses,s}); }
  async responde(s){ await this.pc.setRemoteDescription({type:'offer',sdp:s}); this.rem=true; await this._pend(); await this.pc.setLocalDescription(); const r=await this._reune(); if(!this.fin) this.R._dice(this.id,{t:'respuesta',ses:this.ses,s:r}); }
  async acepta(s){ if(this.pc.signalingState!=='have-local-offer') return; await this.pc.setRemoteDescription({type:'answer',sdp:s}); this.rem=true; await this._pend(); }
  async _pend(){ for(const c of (this.pe||[]).splice(0)) await this._mete(c); }
  async _mete(c){ if(!this.rem){ (this.pe=this.pe||[]).push(c); return; } try{ await this.pc.addIceCandidate({candidate:String(c.c).slice(0,400),sdpMid:c.m===null?null:String(c.m),sdpMLineIndex:typeof c.l==='number'?c.l:null}); }catch(e){} }
  cierra(){ if(this.fin) return; this.fin=true; clearTimeout(this.th); const ok=this.ok; this.ok=false; try{ this.pc.close(); }catch(e){} this.R._baja(this,ok); }
}

// ---------------------------------------------------------------- la red de la sala: quién hay y cómo se llega a cada uno
class Red{
  // oye: {entra(id), sale(id), ev(id,obj), pos(id,DataView), cambia()}
  constructor(oye){ this.o=oye; this.yo=hexa(alAzar(8)); this.P=new Map(); this.V=new Map(); this.den=new Set(); this.bye=new Map(); }
  async abre(codigo){ this.cod=codigo; const ll=await llavesSala(codigo); if(this.fin) return; this.t0=performance.now(); this.C=new Cartero(ll,this.yo,o=>this._carta(o),()=>{ if(this.C&&this.C.vivos===1&&!this.saludado){ this.saludado=true; this.saluda(); } this.o.cambia(); }); this.tic=setInterval(()=>this._tic(),500); this.tH=performance.now(); }
  // V: por cada uno que se sabe que está, {t: cuándo se supo de él, n: intentos, sig: cuándo toca el siguiente}. P: conexiones directas, en marcha o hechas
  saluda(para){ this.tH=performance.now(); this.C.manda({t:'hola',v:RED_V,...(para?{para}:{})}); }
  get dentro(){ return [...this.den]; }
  directo(id){ const p=this.P.get(id); return !!(p&&p.ok); }
  // un tercero que ve a los dos
  puente(id){ let m=null; for(const p of this.P.values()) if(p.ok&&p.veo&&p.veo.has(id)&&(!m||(p.rtt||999)<(m.rtt||999))) m=p; return m; }
  _dice(id,o){ const b=this.puente(id); if(b) this._man(b,{t:'pasa',a:id,m:o}); this.C.manda({...o,para:id}); }
  _sabe(id){ let v=this.V.get(id); if(!v){ if(this.V.size>=24) return null; v={n:0,sig:0}; this.V.set(id,v); } v.t=performance.now(); return v; }
  _carta(o){ if(o.para&&o.para!==this.yo) return; const id=o.de; if(o.t==='hola'){ if(o.v!==RED_V){ this.otra=true; this.o.cambia(); return; } if((this.bye.get(id)||0)>performance.now()) return; const v=this._sabe(id); if(!v) return; if(this.yo<id) this._intenta(id); else if(!o.para&&!(this.P.get(id)||{}).ok&&performance.now()-(v.res||-1e9)>2500){ v.res=performance.now(); this.saluda(id); } } else this._trato(id,o); }
  // lo que se dicen dos para conectarse: el de identificador menor invita y el otro responde
  _trato(id,o){ if(typeof o.ses!=='string'||o.ses.length>12) return; let p=this.P.get(id); if(o.t==='oferta'&&this.yo>id&&typeof o.s==='string'&&o.s.length<12000){ if(p&&p.ses===o.ses) return; if(p&&p.ok&&!p.mal&&performance.now()-p.vivo<2500) return; if(!this._sabe(id)) return; if(p){ p.reemplaza=true; p.cierra(); } p=new Par(this,id,o.ses,false); this.P.set(id,p); p.responde(o.s).catch(()=>p.cierra()); }
    else if(p&&p.ses===o.ses){ if(o.t==='respuesta'&&p.ofrece&&typeof o.s==='string'&&o.s.length<12000) p.acepta(o.s).catch(()=>p.cierra()); else if(o.t==='hielo'&&Array.isArray(o.h)) for(const c of o.h.slice(0,30)) if(c) p._mete(c); } }
  _intenta(id){ const v=this._sabe(id),t=performance.now(); if(!v||t<v.sig) return; const p=this.P.get(id); if(p){ if(p.ok||t-p.t<13000) return; p.reemplaza=true; p.cierra(); } v.n++; v.sig=t+[0,2000,4000,9000,20000,30000][Math.min(5,v.n)]; const q=new Par(this,id,hexa(alAzar(4)),true); this.P.set(id,q); q.invita().catch(()=>q.cierra()); }
  _sube(p){ const v=this.V.get(p.id); if(v){ v.n=0; v.sig=0; } p.vivo=performance.now(); this._veo(); this._entra(p.id); this.o.cambia(); }
  _baja(p){ if(this.P.get(p.id)===p) this.P.delete(p.id); if(this.fin) return; const v=this.V.get(p.id); if(v&&!p.reemplaza) v.caido=performance.now(); this._veo(); this.o.cambia(); }
  _entra(id){ if(this.den.has(id)) return; this.den.add(id); this.o.entra(id); }
  _saca(id){ if(!this.den.delete(id)) return; this.o.sale(id); }
  _veo(){ const L=[...this.P.values()].filter(p=>p.ok).map(p=>p.id); for(const p of this.P.values()) if(p.ok) this._man(p,{t:'veo',l:L}); }
  _tic(){ const t=performance.now(),solo=!this.den.size; if(t-this.tH>(t-this.t0<40000?3500:solo?9000:15000)) this.saluda();
    for(const p of [...this.P.values()]){ if(p.ok&&((p.mal&&t-p.mal>5000)||t-p.vivo>9000)) p.cierra(); else if(!p.ok&&t-p.t>(p.ofrece?13000:16000)) p.cierra(); }
    for(const [id,v] of [...this.V]){ const d=this.directo(id),b=!d&&this.puente(id); if(d||b){ v.t=t; this._entra(id); } if(!d&&this.yo<id&&(t-v.t<30000)) this._intenta(id); if(!d&&!b&&this.den.has(id)&&t-(v.caido||(v.caido=t))>6000) this._saca(id); else if(d||b) v.caido=0; if(!d&&!b&&t-v.t>45000) this.V.delete(id); } if(this.ticO) this.ticO(t); }
  // ---- mensajes entre los de la sala
  _man(p,o){ try{ p.ev.send(typeof o==='string'?o:JSON.stringify(o)); return true; }catch(e){ return false; } }
  manda(id,o){ const p=this.P.get(id); if(p&&p.ok) return this._man(p,o); const b=this.puente(id); return !!b&&this._man(b,{t:'pasa',a:id,m:o}); }
  todos(o){ for(const id of this.den) this.manda(id,o); }
  _ev(p,s){ let o; try{ o=JSON.parse(s); }catch(e){ return; } if(!o||typeof o!=='object') return; if(o.t==='veo'){ p.veo=new Set((Array.isArray(o.l)?o.l:[]).filter(x=>typeof x==='string'&&ID_RED.test(x)&&x!==this.yo).slice(0,16)); for(const id of p.veo) if(!((this.bye.get(id)||0)>performance.now())) this._sabe(id); return; }
    if(o.t==='pasa'){ const m=o.m; if(!m||typeof m!=='object'||typeof o.a!=='string'||!ID_RED.test(o.a)) return; if(o.a!==this.yo){ const q=this.P.get(o.a); if(q&&q.ok&&!o.de) this._man(q,{t:'pasa',a:o.a,de:p.id,m}); return; } if(typeof o.de!=='string'||!ID_RED.test(o.de)||o.de===this.yo) return; if(['oferta','respuesta','hielo'].includes(m.t)) return this._trato(o.de,m); if(m.t==='adios') return this._adios(o.de); return this._de(o.de,m); }
    if(o.t==='adios') return this._adios(p.id); this._de(p.id,o); }
  _de(id,o){ if(!this.den.has(id)){ if(!this._sabe(id)) return; this._entra(id); } this.o.ev(id,o); }
  _adios(id){ this.bye.set(id,performance.now()+4000); const p=this.P.get(id); if(p){ p.reemplaza=true; p.cierra(); } this.V.delete(id); this._saca(id); this.o.cambia(); }
  // datos sueltos (posiciones y reloj): si se pierde uno, no se repite. A quien no se ve directamente se le mandan por el puente, con su dirección delante (7) y, al llegar, la del que lo envía (8)
  suelta(id,b){ const p=this.P.get(id); try{ if(p&&p.ok){ if(p.ps.bufferedAmount<16000) p.ps.send(b); return; } const q=this.puente(id); if(q&&q.ps.bufferedAmount<16000) q.ps.send(une(new Uint8Array([7]),deHexa(id),new Uint8Array(b.buffer||b,b.byteOffset||0,b.byteLength))); }catch(e){} }
  _ps(p,b){ const u=new Uint8Array(b); if(u[0]===7&&u.length>9){ const q=this.P.get(hexa(u.subarray(1,9))); if(q&&q.ok&&q.ps.bufferedAmount<16000) try{ q.ps.send(une(new Uint8Array([8]),deHexa(p.id),u.subarray(9))); }catch(e){} return; } if(u[0]===8&&u.length>9){ const id=hexa(u.subarray(1,9)); if(this.den.has(id)) this.o.pos(id,new DataView(b,9)); return; } this.o.pos(p.id,new DataView(b)); }
  cierra(){ if(this.fin) return; for(const id of this.den) this.manda(id,{t:'adios'}); this.fin=true; clearInterval(this.tic); const P=[...this.P.values()],C=this.C; setTimeout(()=>{ for(const p of P) p.cierra(); if(C) C.cierra(); },250); }
}
if(typeof module!=='undefined') module.exports={Red,Cartero,Firma,porG,llavesSala,codigoNuevo,codigoLimpio};
