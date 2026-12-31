// OSD de Betaflight tal como lo pinta HDZero: rejilla de 50x18 con la fuente de las gafas (proyecto HDZero Goggle, licencia MIT).
// En las filas de arriba, que la configuración de los drones deja libres, va el marcador de carrera con la misma fuente.
'use strict';
class OSD{
  constructor(){ this.cw=36; this.ch=54; this.C=50; this.F=18; this.cv=new OffscreenCanvas(this.cw*this.C,this.ch*this.F); this.g=this.cv.getContext('2d'); this.prev=new Uint16Array(this.C*this.F).fill(65535); this.n=-1; this.T=new Map(); this.tn=new Map(); this.y0=1e9; this.y1=0; }
  async carga(pk){ this.f=await createImageBitmap(new Blob([pk.get('osd/btfl.webp')],{type:'image/webp'})); }
  _fuente(color){ if(!color) return this.f; let c=this.tn.get(color); if(!c){ c=new OffscreenCanvas(this.f.width,this.f.height); const g=c.getContext('2d'); g.drawImage(this.f,0,0); g.globalCompositeOperation='multiply'; g.fillStyle=color; g.fillRect(0,0,c.width,c.height); g.globalCompositeOperation='destination-in'; g.drawImage(this.f,0,0); this.tn.set(color,c); } return c; }
  _toca(y,h){ this.y0=Math.min(this.y0,Math.max(0,Math.floor(y))); this.y1=Math.max(this.y1,Math.min(this.cv.height,Math.ceil(y+h))); }
  // rejilla que manda la controladora
  pinta(o){ if(o.n===this.n) return; this.n=o.n; const {cw,ch,g}=this; for(let y=0;y<Math.min(this.F,o.filas);y++) for(let x=0;x<Math.min(this.C,o.cols);x++){ const v=o.H[o.p+y*o.paso+x],k=y*this.C+x; if(v===this.prev[k]) continue; this.prev[k]=v; g.clearRect(x*cw,y*ch,cw,ch); this._toca(y*ch,ch); const a=(v&255)|((v>>8&1)<<8); if((v&255)&&(v&255)!==32) g.drawImage(this.f,(a&15)*cw,(a>>4)*ch,cw,ch,x*cw,y*ch,cw,ch); } }
  // texto propio: id, posición en celdas, escala y color; al: 0 izquierda, .5 centro, 1 derecha. Solo repinta lo que cambia
  texto(id,s,x,y,e=1,color=null,al=0){ const a=this.T.get(id); s=s||''; if(a&&a.s===s&&a.color===color&&a.x===x&&a.y===y&&a.e===e) return; const {cw,ch,g}=this; if(a&&a.s){ const w=a.s.length*cw*a.e; g.clearRect(a.x*cw-w*a.al,a.y*ch,w,ch*a.e); this._toca(a.y*ch,ch*a.e); } this.T.set(id,{s,x,y,e,color,al}); if(!s) return; const f=this._fuente(color),w=s.length*cw*e,x0=x*cw-w*al; for(let i=0;i<s.length;i++){ const c=s.charCodeAt(i); if(c>32&&c<96) g.drawImage(f,(c&15)*cw,(c>>4)*ch,cw,ch,x0+i*cw*e,y*ch,cw*e,ch*e); } this._toca(y*ch,ch*e); }
  // franja cambiada desde la última vez: [y, alto] o null
  cambio(){ if(this.y1<=this.y0) return null; const r=[this.y0,this.y1-this.y0]; this.y0=1e9; this.y1=0; return r; }
  vacia(){ this.prev.fill(65535); this.T.clear(); this.g.clearRect(0,0,this.cv.width,this.cv.height); this.n=-1; this.y0=0; this.y1=this.cv.height; }
}
if(typeof module!=='undefined') module.exports={OSD};
