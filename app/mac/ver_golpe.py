#!/usr/bin/env python3
# ver_golpe.py [--pagina RUTA/pirque.html] [--sale CARPETA] [--dron STB5] [--pista gp2] [--nivel m]
# Un golpe contra la manga y otro contra el cabezal de la primera puerta, vistos por la cámara del dron y desde fuera, para mirar cómo se abre la malla.
# Abre un Chrome aparte, sin ventana y con su propio perfil; el piloto automático vuela su trazada corrida lo justo para dar con medio dron. Deja los fotogramas en CARPETA y escribe lo que marca el núcleo en cada uno.
import sys,os,json,subprocess,tempfile,threading,time,fcntl,urllib.parse,base64
AQ=os.path.dirname(os.path.abspath(__file__)); op=dict(zip(sys.argv[1::2],sys.argv[2::2])); T=tempfile.mkdtemp(prefix='pirque_golpe.')
PAG=op.get('--pagina',AQ+'/../Pirque GP.app/Contents/Resources/pirque.html'); SALE=op.get('--sale',T); PRE=os.environ.get('PREVIO','')   # PREVIO: otro javascript delante, para probar este guion sin tarjeta gráfica
C=os.environ.get('CHROME') or next((p for p in ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',os.path.expanduser('~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')] if os.path.exists(p)),''); BAN=os.environ.get('BANDERAS','--use-angle=metal --enable-gpu').split()
if not C: sys.exit('No encuentro Google Chrome')
url=lambda r:'file://'+urllib.parse.quote(os.path.realpath(r))
JS=r'''window.verGolpe=async({pista,dron,nivel,parte,cortes})=>{
  const c=J.cfg,M=J.M,D=[],FT=window.FT={},L0=console.log; console.log=(...a)=>{ const m=/^FOTO (\S+) \d+ (\S+) $/.exec(a[0]); if(m) FT[m[1]]=(FT[m[1]]||'')+m[2]; else L0(...a); };
  J._raf=()=>{}; if(J.estado!=='menu') J.menu(); Object.assign(c,{dron,pista,fantasma:'no',guia:'no',viento:0,vueltas:1}); await J.escena(); await J.prepara();
  // la trazada, corrida de lado hasta el borde de la manga o hacia arriba hasta el del cabezal
  const L=copia(J.pk.json('lineas.json').find(l=>l.pista===pista&&l.nivel===nivel&&l.escala===J.escala&&l.drones.includes(dron))),g=J.P.puertas[0],f=[Math.cos(g.yaw),Math.sin(g.yaw)],de=p=>{ const x=p[0]-g.x,y=p[1]-g.y; return [x*f[0]+y*f[1],y*f[0]-x*f[1],p[2]-g.z]; };
  const tr=new Trazada(L); let q=null; for(let t=0,a=null;t<30&&!q;t+=.005){ const b=de(tr.en(t).p); if(a&&a[0]<0&&b[0]>=0&&Math.abs(b[1])<2) q=b; a=b; }
  const dy=parte==='manga'?(q[1]<0?-1:1)*g.iw-q[1]:0,dz=parte==='cabezal'?g.ih-q[2]:0,mu=p=>{ p[0]-=f[1]*dy; p[1]+=f[0]*dy; p[2]+=dz; }; L.salida.p.slice(1).forEach(mu); L.p.forEach(mu);
  await J.vuela({auto:L,sinSonido:true}); const cu=M.cuadro,lado=q[1]<0?-1:1; let t=1000,k=0; J.tw=null;
  const foto=async n=>{ if(!M.fmt) return; for(let i=0;i<14;i++) J.pinta(t); await saca(J,n); };
  const fuera=async(n,s)=>{ const o=(x,y,z)=>[g.x+x*f[0]-y*f[1],g.y+x*f[1]+y*f[0],g.z+z]; J.estado='golpe'; J.vista={p:o(1.5,-lado*1.5,1.75),a:o(.15,lado*(parte==='manga'?.75:.1),parte==='manga'?1.05:1.45),tx:.75}; J.sol=J.mod.entero(dron,J.pala,[s[0],s[1],s[2]],[s[6],s[7],s[8],s[9]]); M.cuadro=st=>{ J._golpes(st); st.moqueta=null; cu.call(M,st); }; try{ await foto(n); } finally{ delete M.cuadro; J.estado='vuelo'; } };
  let max=0,tubo=0,v0=0,vm=99,pico=0; const sa=J._sacude; J._sacude=function(s,...a){ pico=Math.max(pico,s[70]); tubo=Math.max(tubo,s[34]); return sa.call(this,s,...a); };   // el núcleo da el pico desde la lectura anterior
  for(let i=0;i<240*14&&k<cortes.length;i++){ t+=1000/240; pico=0; J.avanza(t); const s=J.N.estado(),p=de(s),v=Math.hypot(s[3],s[4],s[5]); if(M.fmt&&i%4===0) J.pinta(t); if(p[0]>-3&&p[0]<-.3) v0=v; if(p[0]>-.3&&p[0]<2.5){ max=Math.max(max,pico); vm=Math.min(vm,v); }
    if(Math.abs(p[1])<3&&p[0]>cortes[k]&&p[0]<cortes[k]+1){ const te=J.te; D.push({x:+p[0].toFixed(2),y:+p[1].toFixed(2),z:+p[2].toFixed(2),kmh:+(v*3.6).toFixed(1),g:+pico.toFixed(2),abre:te&&+(te.a*57.3).toFixed(0),ms:te&&+((J.N.t-te.t)*1000).toFixed(0)}); await foto(parte+k+'_dron'); await fuera(parte+k+'_fuera',Array.from(s)); k++; } }
  console.log=L0; delete J._sacude; return {parte,borde:[g.iw,g.ih],corrida:[+dy.toFixed(2),+dz.toFixed(2)],gMalla:+max.toFixed(1),golpeTubo:+tubo.toFixed(1),antes:+(v0*3.6).toFixed(1),minimo:+(vm*3.6).toFixed(1),choques:J.choques,roces:J.roces,armado:!!J.N.estado()[42],err:M.err.slice(0,3),D,fotos:Object.keys(FT)}; };1'''
class Nav:   # un Chrome sin ventana que se maneja por dos tuberías, sin abrir ningún puerto
    def __init__(s,u):
        r3,w3=os.pipe(); r4,w4=os.pipe()
        def antes(): x=fcntl.fcntl(r3,fcntl.F_DUPFD,40); y=fcntl.fcntl(w4,fcntl.F_DUPFD,40); os.dup2(x,3); os.dup2(y,4)
        s.P=subprocess.Popen([C,f'--user-data-dir={T}/perfil','--headless=new','--remote-debugging-pipe',*BAN,'--window-size=1440,1000','--no-first-run','--no-default-browser-check','--mute-audio','--allow-file-access-from-files','about:blank'],preexec_fn=antes,close_fds=False,stdout=subprocess.DEVNULL,stderr=open(T+'/registro.txt','wb'))
        os.close(r3); os.close(w4); s.w=w3; s.r=r4; s.esp={}; s.can=threading.Condition(); s.i=0; s.con=[]; threading.Thread(target=s.lee,daemon=True).start()
        t=[x for x in s.cdp('Target.getTargets')['targetInfos'] if x['type']=='page'][0]; s.ses=s.cdp('Target.attachToTarget',targetId=t['targetId'],flatten=True)['sessionId']; s.cdp('Runtime.enable'); s.cdp('Page.enable'); s.cdp('Page.navigate',url=u)
    def lee(s):
        b=bytearray()
        while d:=os.read(s.r,1<<20):
            b+=d
            while (i:=b.find(0))>=0:
                m=json.loads(bytes(b[:i])); del b[:i+1]
                with s.can:
                    if 'id' in m: s.esp[m['id']]=m
                    elif m.get('method')=='Runtime.exceptionThrown': s.con.append('EXCEPCION '+json.dumps(m['params']['exceptionDetails'])[:400])
                    elif m.get('method')=='Runtime.consoleAPICalled' and m['params']['type']=='error': s.con.append(' '.join(str(x.get('value',x.get('description',''))) for x in m['params']['args'])[:300])
                    s.can.notify_all()
    def cdp(s,met,tope=60,**p):
        s.i+=1; k=s.i; o={'id':k,'method':met,'params':p}
        if getattr(s,'ses',None): o['sessionId']=s.ses
        os.write(s.w,json.dumps(o).encode()+b'\0'); fin=time.time()+tope
        with s.can:
            while k not in s.esp:
                if not s.can.wait(max(.01,fin-time.time())) and time.time()>fin: raise TimeoutError(met)
            m=s.esp.pop(k)
        if 'error' in m: raise RuntimeError(met+' '+json.dumps(m['error'])[:300])
        return m['result']
    def js(s,e,tope=60):
        r=s.cdp('Runtime.evaluate',tope,expression=e,awaitPromise=True,returnByValue=True)
        if 'exceptionDetails' in r: raise RuntimeError(json.dumps(r['exceptionDetails'])[:600])
        return r['result'].get('value')
if PRE:
    h=open(PAG,encoding='utf8').read(); base=url(os.path.dirname(PAG))+'/'; PAG=T+'/pagina.html'; open(PAG,'w',encoding='utf8').write(f'<!doctype html><base href="{base}">\n'+h.replace('<!doctype html>','',1).replace('// Arranque de la página',open(PRE,encoding='utf8').read()+'\n// Arranque de la página',1))
os.makedirs(SALE,exist_ok=True); N=Nav(url(PAG))
try:
    t=time.time()
    while not N.js('!!window.LISTO'):
        if time.time()-t>90: sys.exit('la página no arranca: '+json.dumps(N.con[:4],ensure_ascii=False))
        time.sleep(.2)
    print(json.dumps(N.js('[VERSION,EQUIPO,navigator.userAgent.replace(/^.*(Chrome\\/[0-9.]+).*$/,"$1"),J.M.err.slice(0,3)]'),ensure_ascii=False),flush=True); N.js(JS)
    for parte in ('manga','cabezal'):
        r=N.js(f"verGolpe({json.dumps(dict(pista=op.get('--pista','gp2'),dron=op.get('--dron','STB5'),nivel=op.get('--nivel','m'),parte=parte,cortes=[-.6,0,.15,.4,.9,2]))})",150); D=r.pop('D'); print(json.dumps(r,ensure_ascii=False)); [print('  ',json.dumps(d)) for d in D]
        for k in r['fotos']: open(f'{SALE}/{k}.jpg','wb').write(base64.b64decode(N.js(f'FT[{json.dumps(k)}]')))
    if N.con: print('consola',json.dumps(N.con[:5],ensure_ascii=False))
    print('fotogramas en',SALE)
finally:
    try: N.cdp('Browser.close',5)
    except Exception: pass
    try: N.P.wait(5)
    except Exception: N.P.terminate()
