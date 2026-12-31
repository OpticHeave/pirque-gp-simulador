// Arranque de la página
'use strict';
(async()=>{
  const T=window.PRUEBA||{},cv=T.lienzo||$('#c'),carga=$('#carga'),que=$('#carga .que'); const prog=(p,t)=>{ carga.style.setProperty('--p',Math.round(p*100)+'%'); if(t) que.textContent=t; return new Promise(r=>setTimeout(r,0)); };
  const falla=(t,d,recarga)=>{ carga.classList.remove('fuera'); carga.classList.add('mal'); que.textContent=t; const e=$('#carga .det'); e.textContent=d||''; e.append(h('br'),h('small',equipoCorto(window.J))); if(recarga) e.append(h('br'),h('button.b',{style:'margin-top:16px',onclick:()=>location.reload()},'Recargar')); };
  addEventListener('error',e=>console.error('ERROR',e.message,e.filename,e.lineno)); addEventListener('unhandledrejection',e=>console.error('ERROR',e.reason&&e.reason.stack||e.reason));
  const J=window.J=new Juego(); J.manual=!!T.manual;
  try{
    if(!navigator.gpu) return falla('Este navegador no tiene WebGPU','Abre el simulador con Google Chrome o Microsoft Edge al día.'); const g=grafica();
    if(!/Chrome\//.test(navigator.userAgent)) await new Promise(r=>{ falla('Ábrelo con Google Chrome o Microsoft Edge','En Safari y en Firefox no está probado.'); const b=h('button.b',{style:'margin-top:16px',onclick:()=>{ carga.classList.remove('mal'); $('#carga .det').textContent=''; r(); }},'Seguir de todos modos'); $('#carga .det').append(h('br'),b); });
    prog(.01,'Leyendo los recursos'); const pk=window.PAQUETE?await Paquete.propio(PAQUETE,p=>prog(.02+.18*p)):await Paquete.http('/assets/',LISTA);
    // la imagen final no necesita más de 1600 líneas: así la pantalla Retina no le cuesta de más a la gráfica
    const fijo=/lienzo=(\d+)x(\d+)/.exec(location.hash); const talla=()=>{ const d=Math.min(devicePixelRatio||1,(J.lineas||1600)/Math.max(1,innerHeight)); cv.width=fijo?+fijo[1]:Math.round(innerWidth*d); cv.height=fijo?+fijo[2]:Math.round(innerHeight*d); if(J.M&&J.estado!=='carga') J._sucio=true; }; talla(); addEventListener('resize',talla); J.on('lienzo',talla);
    await J.arranca(pk,createSim,cv,(p,t)=>prog(.2+.8*p,t),Object.assign(g.t==='integrada'?{shN:4096,aniso:4}:{},window.AJUSTES_MOTOR,T.motor)); J.talla(); const ui=window.ui=new UI(J); carga.classList.add('fuera'); if(J.M.dev) J.M.dev.lost.then(i=>{ if(i.reason!=='destroyed'){ apuntaCaida(); falla('La tarjeta gráfica ha dejado de responder','Al recargar se abre con el dibujo ligero. '+(i.message||''),true); } });
    if(J.M.err.length) ui.aviso('La gráfica ha dado un error: '+J.M.err[0].slice(0,260)+' ('+equipoCorto(J)+')',30000);
    else if(SISTEMA==='Windows'&&g.t==='ninguna') ui.aviso('El navegador no está usando la tarjeta gráfica. Activa la aceleración por hardware en su configuración.',20000);
    else if(SISTEMA==='Windows'&&g.t==='integrada'&&!LANZADOR&&EQUIPO) ui.aviso(`Vas con la gráfica integrada (${g.n}). Si tu ordenador tiene otra, ciérralo y ábrelo con «ABRIR EN WINDOWS».`,12000);
    if(J.N.err&&J.N.err.length) console.warn('CLI',J.N.err.slice(0,5));
    let wl=null; J.on('estado',async()=>{ try{ if(J.estado==='vuelo'&&!wl&&navigator.wakeLock){ wl=await navigator.wakeLock.request('screen'); wl.addEventListener('release',()=>{ wl=null; }); } else if(J.estado==='menu'&&wl) wl.release(); }catch(e){} }); window.T_LISTO=performance.now(); window.LISTO=true; if(/medir/.test(location.hash)){ await bancoCompleto(J); window.close(); }
  }catch(e){ console.error('ERROR',e.stack||e); const s=/WebGPU no disponible/.test(e.message||''); falla(s?'El navegador no puede usar la tarjeta gráfica':'No se ha podido arrancar',s?'Actualiza el navegador y los controladores de la gráfica, y comprueba que la aceleración por hardware está activada en la configuración del navegador.':String(e.message||e)); }
})();
