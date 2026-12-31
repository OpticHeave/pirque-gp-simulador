// En qué ordenador se está: sistema, navegador y tarjeta gráfica. De aquí salen los avisos, la calidad de partida y el informe que se copia en «Ajustes»
'use strict';
const SISTEMA=(u=>/Windows/.test(u)?'Windows':/Macintosh/.test(u)?'Mac':/Linux|CrOS/.test(u)?'Linux':'')(typeof navigator!=='undefined'?navigator.userAgent||'':'');
const LANZADOR=typeof location!=='undefined'&&/lanzador/.test(location.hash);   // abierto con «ABRIR EN WINDOWS», que le pide a Windows la gráfica potente
// Limpia el nombre que da WebGL y dice de qué clase es: «propia» (una tarjeta), «integrada» (va dentro del procesador) o «ninguna» (la imagen la hace el procesador)
//   ANGLE (Intel, Intel(R) UHD Graphics 620 (0x00005917) Direct3D11 vs_5_0 ps_5_0, D3D11)  ->  Intel UHD Graphics 620, integrada
function claseGrafica(s){
  s=String(s||''); let n=s.replace(/^ANGLE \(/,'').replace(/\((R|TM|C)\)/gi,'').replace(/ *\(0x[0-9a-f]+\)/gi,'').replace(/^[^,()]*, */,'').replace(/ANGLE Metal Renderer: */,'').replace(/ +Direct3D.*$|, *(D3D1[12]|OpenGL|Vulkan|Unspecified).*$/i,'').replace(/ {2,}/g,' ').trim();
  if(s.startsWith('ANGLE (')&&(n.match(/\)/g)||[]).length>(n.match(/\(/g)||[]).length) n=n.replace(/\)$/,'');
  let t=''; if(/swiftshader|llvmpipe|softpipe|basic render|\bwarp\b/i.test(s)) t='ninguna'; else if(/apple|nvidia|geforce|quadro|tesla/i.test(n)) t='propia';
  else if(/intel|iris|uhd|\barc\b/i.test(n)) t=/\barc\b.*\b[ab]\d{3}m?\b|\bdg1\b/i.test(n)?'propia':'integrada';
  else if(/amd|radeon|\bati\b/i.test(n)) t=/\brx\b|radeon pro|radeon vii|\br9\b|firepro|\bpro w/i.test(n)?'propia':'integrada'; else if(/adreno|qualcomm|mali/i.test(n)) t='integrada';
  return {n,t};
}
let _graf=null;
// WebGPU solo da el fabricante y la familia; WebGL va por la misma gráfica y da el nombre entero
function grafica(){ if(_graf) return _graf; let s=''; try{ const c=document.createElement('canvas'); c.width=c.height=1; const g=c.getContext('webgl'),x=g&&g.getExtension('WEBGL_debug_renderer_info'); if(g) s=g.getParameter(x?x.UNMASKED_RENDERER_WEBGL:g.RENDERER); const l=g&&g.getExtension('WEBGL_lose_context'); if(l) l.loseContext(); }catch(e){} return _graf=claseGrafica(s); }
// Edge también lleva «Chrome/» en su nombre: manda el más concreto
function navegadorDe(u){ const m=/\b(Edg|OPR|Firefox)\/(\d+)/.exec(u)||/\b(Chrome)\/(\d+)/.exec(u)||/\b(Version)\/(\d+)/.exec(u); return m?({Edg:'Edge',OPR:'Opera',Version:'Safari'}[m[1]]||m[1])+' '+m[2]:''; }
// Si la gráfica deja de responder, se apunta: al recargar la página se arranca con el dibujo ligero
const apuntaCaida=()=>{ try{ sessionStorage.setItem('pirque.caida','1'); }catch(e){} };
const leeCaida=()=>{ try{ const c=sessionStorage.getItem('pirque.caida'); sessionStorage.removeItem('pirque.caida'); return !!c; }catch(e){ return false; } };
// Una línea para los errores: con una captura basta
// quién lo ha hecho y cómo encontrarle: sale al cargar, en el menú y en «Ajustes»
const AUTOR={n:'delaCasa',canal:'https://www.youtube.com/@delacasa93',video:'https://youtu.be/-ZTnSt8Wm2E',form:'https://forms.gle/vviPioA7ZJWTy8W38',club:'https://www.instagram.com/droneracechile'};
function equipoCorto(J){ const i=J&&J.M&&J.M.info||{}; return ['v'+VERSION,navegadorDe(navigator.userAgent),SISTEMA,grafica().n||[i.vendor,i.architecture].filter(Boolean).join(' ')].filter(Boolean).join(' · '); }
// Informe completo, para pegarlo en un mensaje. No lleva nombre, ni rutas, ni nada que no sea del ordenador, la emisora y el rendimiento
async function informe(J,med){
  const M=J.M,i=M.info||{},g=grafica(),E=J.em,p=E.mando(),r=J.ritmo(); let so=SISTEMA; try{ const v=await navigator.userAgentData.getHighEntropyValues(['platformVersion','architecture']); so=SISTEMA==='Windows'?'Windows '+(parseInt(v.platformVersion)>=13?11:10):SISTEMA+' '+v.platformVersion; so+=' '+(v.architecture||''); }catch(e){}
  return [`Pirque GP v${VERSION}${EQUIPO?' (copia para pilotos)':''} · ${navegadorDe(navigator.userAgent)||'navegador sin identificar'} · ${so.trim()}${SISTEMA==='Windows'?LANZADOR?' · con ABRIR EN WINDOWS':' · abierto directamente':''}`,
    `Gráfica: ${g.n||'?'}${g.t?` (${g.t})`:''} · WebGPU: ${[i.vendor,i.architecture,i.device].filter(Boolean).join(' ')||'?'}`,
    `Procesador: ${navigator.hardwareConcurrency||'?'} hilos · memoria: ${navigator.deviceMemory?(navigator.deviceMemory>=8?'8 GB o más':navigator.deviceMemory+' GB'):'?'} · pantalla: ${Math.round(screen.width*devicePixelRatio)}×${Math.round(screen.height*devicePixelRatio)} al ${Math.round(devicePixelRatio*100)} %`,
    `Calidad: ${J.cfg.calidad==='auto'?`automática, escalón ${J.iE||0} de ${ESCALONES.length-1}`:J.cfg.calidad} · ${M.IW}×${M.IH}${M.ligero?' ligero':''} · imagen final ${J.cv.width}×${J.cv.height}${J.costeG?` · al arrancar, ${J.costeG.toFixed(1)} ms por fotograma`:''}`,
    r&&`Último vuelo: ${r.fps.toFixed(1)} fps · 99 %: ${r.p99.toFixed(1)} ms · CPU ${r.cpu.toFixed(1)} ms · gráfica ${r.gpu.toFixed(1)} ms`, med&&'Medida: '+med,
    `Emisora: ${p?`${p.id} · ${p.axes.length} ejes, ${p.buttons.length} botones`:'no conectada'}${E.hid?' · lectura directa':''}`,
    (M.err||[]).length&&'Errores de la gráfica: '+M.err.slice(0,3).join(' | ').slice(0,500)].filter(Boolean).join('\n');
}
if(typeof module!=='undefined') module.exports={claseGrafica,navegadorDe};
