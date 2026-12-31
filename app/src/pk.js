// Paquete de recursos: en desarrollo por HTTP; en la versión final embebido en el propio HTML o en ficheros datos_N.js a su lado
'use strict';
class Paquete{
  constructor(){ this.m=new Map(); this.j=new Map(); }
  get(n){ const b=this.m.get(n); if(!b) throw new Error('falta '+n); return b; }
  json(n){ if(!this.j.has(n)) this.j.set(n,JSON.parse(new TextDecoder().decode(this.get(n)))); return this.j.get(n); }
  img(n){ return createImageBitmap(new Blob([this.get(n)],{type:n.endsWith('.png')?'image/png':'image/webp'}),{premultiplyAlpha:'none',colorSpaceConversion:'none'}); }
  // paquete embebido: trozos de base64 en etiquetas <script>; índice {nombre:[inicio,largo,gzip]}
  static async propio(ix,prog){
    const L=window.TROZOS||[...document.querySelectorAll('script[data-t]')],B=[]; let i=0; for(const e of L){ const t=typeof e==='string'?e:e.textContent; B.push(Uint8Array.fromBase64?Uint8Array.fromBase64(t):new Uint8Array(await (await fetch('data:application/octet-stream;base64,'+t)).arrayBuffer())); if(e.remove) e.remove(); if(prog) await prog(++i/L.length); } window.TROZOS=null;
    const n=B.reduce((a,b)=>a+b.length,0),u=new Uint8Array(n); let o=0; for(const b of B){ u.set(b,o); o+=b.length; } const p=new Paquete(); await Promise.all(Object.entries(ix).map(async([k,[a,l,z]])=>{ let d=u.subarray(a,a+l); if(z) d=new Uint8Array(await new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); else d=d.slice(); p.m.set(k,d); })); return p;
  }
  static async http(base,lista){ const p=new Paquete(); await Promise.all(lista.map(async n=>{ const r=await fetch(base+n); if(!r.ok) throw new Error(n+' '+r.status); p.m.set(n,new Uint8Array(await r.arrayBuffer())); })); return p; }
}
if(typeof module!=='undefined') module.exports={Paquete};
