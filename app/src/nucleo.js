// Puente con el núcleo WASM (Betaflight 2026.6.2 + física a 8 kHz)
'use strict';
class Nucleo{
  // fab: createSim de emscripten; bin: bytes de sim.wasm. El módulo se compila una vez y se reutiliza en cada instancia
  static async crea(fab,bin){ const N=new Nucleo(); N.fab=fab; N.mod=await WebAssembly.compile(bin); N.ee=new Map(); N.tab=new Map(); N.M=null; return N; }
  _inst(){ const mod=this.mod; return this.fab({instantiateWasm:(im,ok)=>{ WebAssembly.instantiate(mod,im).then(i=>ok(i,mod)); return {}; }}); }
  static _str(M,s){ const b=new Uint8Array(s.length+1); for(let i=0;i<s.length;i++){ const c=s.charCodeAt(i); b[i]=c<256?c:63; } const p=M._malloc(b.length); M.HEAPU8.set(b,p); return p; }
  // ejecuta la CLI en una instancia aparte y devuelve la EEPROM que guardaría la controladora
  async eeprom(cli,extra=[]){ const tx=cli.replace(/\r\n?/g,'\n').split('\n').filter(l=>!/^\s*(#.*)?$/.test(l)||/^\s*#\s*$/.test(l)&&false); const i=tx.map(l=>l.trim()).lastIndexOf('save'); const base=i>=0?tx.slice(0,i):tx; const T=base.concat(extra,['save','']).join('\n'); const c=this.ee.get(T); if(c) return c;
    const M=await this._inst(); M._sim_boot(); let p=Nucleo._str(M,T); M._bf_cli_exec(p,T.length); const out=M.UTF8ToString(M._bf_cli_output()); M._free(p); if(!M._bf_reboot_requested()){ p=Nucleo._str(M,'\nsave\n'); M._bf_cli_exec(p,6); M._free(p); }
    const err=[...new Set(out.split('\n').filter(l=>l.includes('###ERROR IN set')||l.includes('###ERROR IN ')&&!l.includes(' save')).filter(l=>!/INVALID NAME: (baro|mag|gps|rangefinder|vtx|rx_spi|camera|led|sdcard|flash)_/.test(l)).map(l=>l.replace(/#/g,'').trim()))]; const r={ee:M.HEAPU8.slice(M._bf_eeprom(),M._bf_eeprom()+M._bf_eeprom_size()),err,ok:!!M._bf_reboot_requested()}; if(this.ee.size>12) this.ee.clear(); this.ee.set(T,r); return r; }
  // o: {p:parámetros físicos, cli, extra, cols:[[tipo,id,...]], sale:[x,y,z,guiñada], semilla}
  async prepara(o){ const e=await this.eeprom(o.cli,o.extra); const M=await this._inst(); M.HEAPU8.set(e.ee,M._bf_eeprom()); const ix=this.ix||(this.ix=Object.fromEntries([...Array(M._sim_param_count()).keys()].map(i=>[M.UTF8ToString(M._sim_param_name(i)),i])));
    for(const k in o.p){ if(!(k in ix)) throw new Error('parámetro '+k); M._sim_param_set(ix[k],o.p[k]); }
    const kt=['p_d','p_pitch','p_nb','p_cs','p_a0','p_cla','p_clmax','p_cd0','p_k','p_mdd','p_rex','p_flex','p_kap','p_hub','p_mass','p_width'].map(k=>M._sim_param_get(ix[k])).join(); const tb=this.tab.get(kt); if(tb){ M.HEAPU8.set(tb,M._sim_tab()); M._sim_build_with_tab(); } else { M._sim_build(); this.tab.set(kt,M.HEAPU8.slice(M._sim_tab(),M._sim_tab()+M._sim_tab_size())); }
    M._sim_seed(o.semilla||1); M._sim_cols_clear(); for(const c of o.cols||[]) M._sim_col_add(...c.slice(0,12),c[12]||0); M._sim_cols_build(); M._sim_boot(); this.M=M; this.sale=o.sale||[0,0,.03,0]; this.p=o.p; this.err=e.err; this.F=M.HEAPF32; this._ps=M._sim_state()>>2; for(let i=0;i<16;i++) M._sim_rc(i,i===0||i===1||i===3?1500:988); M._sim_place(...this.sale,0); M._sim_step(48000); // seis segundos de gracia tras encender
    this.copia=M.HEAPU8.slice(); return e.err; }
  // vuelve al instante justo antes de armar, con la batería recién puesta
  reinicia(sale,soc){ const M=this.M; M.HEAPU8.set(this.copia); const s=sale||this.sale; M._sim_move(s[0],s[1],s[2],s[3],0); if(soc!==undefined) M._sim_battery(soc); M._sim_seed((Math.random()*4294967295)>>>0||1); }
  par(k,v){ this.M._sim_param_set(this.ix[k],v); }
  rc(i,us){ this.M._sim_rc(i,us); }
  paso(n){ this.M._sim_step(n); }
  get t(){ return this.M._sim_time(); }
  estado(){ const p=this.M._sim_state()>>2; return this.F.subarray(p,p+86); }
  // n posturas a partir de t0 cada dt: 7 números cada una (posición y cuaternión x,y,z,w)
  poses(t0,dt,n){ const p=this.M._sim_poses(t0,dt,n)>>2; return this.F.subarray(p,p+7*n); }
  osd(){ const M=this.M; if(!this._d) this._d=M._malloc(8); const st=M._bf_osd_dims(this._d,this._d+4); return {cols:M.HEAP32[this._d>>2],filas:M.HEAP32[(this._d>>2)+1],paso:st,p:M._bf_osd_screen()>>1,H:M.HEAPU16,n:M._bf_osd_frame()}; }
  lee(nom){ const M=this.M,p=Nucleo._str(M,nom),b=M._malloc(128); const r=M._bf_setting_get(p,b,128); const s=r?M.UTF8ToString(b):null; M._free(p); M._free(b); return s; }
  banco(V,d,Vc=0,Vin=0){ const p=this.M._sim_bench(V,d,Vc,Vin)>>2; const o=this.F.subarray(p,p+6); return {rpm:o[0],T:o[1],Q:o[2],Ib:o[3],i:o[4]}; }
}
if(typeof module!=='undefined') module.exports={Nucleo};
