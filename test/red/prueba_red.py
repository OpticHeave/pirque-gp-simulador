#!/usr/bin/env python3
# prueba_red.py [servicios] [carrera] [--pagina RUTA/pirque.html]   Prueba el modo en línea en este ordenador, con internet de verdad y sin abrir ventanas: dos Chrome aparte, cada uno con su perfil.
#   servicios   con cada uno de los servicios públicos de encuentro por separado, abriendo la página desde el disco como hacen los compañeros: si contesta y cuánto tardan dos en conectarse; y qué deja hacer la red de esta casa
#   carrera     dos simuladores completos (el de la aplicación y la copia para compañeros) en una sala, con pilotos automáticos: misma clasificación, tono a la vez y a qué distancia de donde están se ven los drones
import sys,os,json,subprocess,tempfile,threading,time,fcntl,urllib.parse,random
AQ=os.path.dirname(os.path.abspath(__file__)); A=[a for a in sys.argv[1:] if not a.startswith('--')]; op=dict(zip(sys.argv[1:],sys.argv[2:])); PAG=op.get('--pagina',AQ+'/../../Pirque GP.app/Contents/Resources/pirque.html'); A=[a for a in A if a!=PAG] or ['servicios','carrera']
C=os.environ.get('CHROME') or next((p for p in ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',os.path.expanduser('~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')] if os.path.exists(p)),''); BAN=os.environ.get('BANDERAS','--use-angle=metal --enable-gpu').split()
if not C: sys.exit('No encuentro Google Chrome')
PRE=os.environ.get('PREVIO',''); OTROS=os.environ.get('SERVICIOS','')   # para probar este mismo guion sin internet: otro javascript delante y otros servicios (JSON)
T=tempfile.mkdtemp(prefix='pirque_red.'); url=lambda r: 'file://'+urllib.parse.quote(os.path.realpath(r))
class Nav:
    # un Chrome sin ventana que se maneja por dos tuberías, sin abrir ningún puerto
    n=0
    def __init__(s,u):
        Nav.n+=1; r3,w3=os.pipe(); r4,w4=os.pipe()
        def antes(): x=fcntl.fcntl(r3,fcntl.F_DUPFD,40); y=fcntl.fcntl(w4,fcntl.F_DUPFD,40); os.dup2(x,3); os.dup2(y,4)
        s.reg=open(f'{T}/registro{Nav.n}.txt','wb'); s.P=subprocess.Popen([C,f'--user-data-dir={T}/perfil{Nav.n}','--headless=new','--remote-debugging-pipe',*BAN,'--window-size=1440,900','--no-first-run','--no-default-browser-check','--mute-audio','--autoplay-policy=no-user-gesture-required','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding','--disable-background-timer-throttling','--disable-features=WebRtcHideLocalIpsWithMdns','about:blank'],preexec_fn=antes,close_fds=False,stdout=s.reg,stderr=s.reg)
        os.close(r3); os.close(w4); s.w=w3; s.r=r4; s.esp={}; s.can=threading.Condition(); s.i=0; s.con=[]; threading.Thread(target=s.lee,daemon=True).start()
        t=[x for x in s.cdp('Target.getTargets')['targetInfos'] if x['type']=='page'][0]; s.ses=s.cdp('Target.attachToTarget',targetId=t['targetId'],flatten=True)['sessionId']; s.cdp('Runtime.enable'); s.cdp('Page.enable'); s.cdp('Page.navigate',url=u)
    def lee(s):
        b=bytearray()
        while True:
            try: d=os.read(s.r,1<<20)
            except OSError: return
            if not d: return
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
        if 'exceptionDetails' in r: raise RuntimeError(json.dumps(r['exceptionDetails'])[:500])
        return r['result'].get('value')
    def cierra(s):
        try: s.cdp('Browser.close',5)
        except Exception: pass
        try: s.P.wait(5)
        except Exception: s.P.terminate()
def hasta(N,e,ms):
    t=time.time()
    while time.time()-t<ms/1000:
        if all(n.js(e) for n in N): return round((time.time()-t)*1000)
        time.sleep(.1)
    return -1
def di(*a): print(json.dumps(a,ensure_ascii=False),flush=True)
def servicios():
    open(T+'/red.html','w').write(f'<meta charset="utf8"><script src="{url(AQ+"/red.js")}"></script>'); N=[Nav(url(T+'/red.html')) for _ in range(2)]; hasta(N,'typeof Red!=="undefined"',9000)
    for n in N: n.js('window.abre=(cod,C)=>{ if(window.r) r.cierra(); window.RED_PRUEBA=C; window.X={ev:0}; window.t0=performance.now(); window.tV=window.tE=0; window.r=new Red({entra(){ tE=tE||performance.now()-t0; },sale(){},ev(){ X.ev++; },pos(){},cambia(){ if(r.C&&r.C.vivos) tV=tV||performance.now()-t0; }}); return r.abre(cod); }; 1')
    S=json.loads(OTROS or N[0].js('JSON.stringify(CORREOS)')); cod=lambda: ''.join(random.choice('ABCDEFGHJKMNPQRSTUVWXYZ23456789') for _ in range(12))
    # qué deja hacer la red: direcciones públicas que ven dos servidores distintos desde el mismo puerto. Si coinciden, los demás pueden llegar directamente
    di('red de casa',N[0].js('''(async()=>{ const pc=new RTCPeerConnection({iceServers:CORREOS.hielo}); pc.createDataChannel('x'); const L=[]; pc.onicecandidate=e=>{ if(e.candidate) L.push(e.candidate); }; await pc.setLocalDescription(); await new Promise(r=>setTimeout(r,3500)); pc.close(); const s=L.filter(c=>c.type==='srflx'),v6=a=>a.includes(':'); return {locales:L.filter(c=>c.type==='host').length,ipv6:L.some(c=>v6(c.address||'')&&!/^f[ecd]/i.test(c.address)),publicas:s.length,mismo_puerto:s.map(c=>[c.relatedPort,c.port]).reduce((m,[a,b])=>{ (m[a]=m[a]||[]).push(b); return m; },{})}; })()'''))
    for k in ('mqtt','nostr'):
        for u in S[k]:
            c=cod(); conf=json.dumps({'mqtt':[],'nostr':[],'hielo':S['hielo'],k:[u]}); [n.js(f'abre("{c}",{conf})') for n in N]; e=hasta(N,'r.dentro.length===1',9000); di(u,'se conectan' if e>=0 else 'NO',[n.js('[Math.round(tV),Math.round(tE),r.C.L[0].mal||""]') for n in N])
    c=cod(); [n.js(f'abre("{c}",{json.dumps(S)})') for n in N]; e=hasta(N,'r.dentro.length===1',9000); time.sleep(4); di('todos a la vez',e,[n.js('[Math.round(tV),Math.round(tE),r.C.vivos,r.C.L.filter(b=>!b.ok).map(b=>b.url)]') for n in N])
    di('camino',N[0].js('''(async()=>{ const p=[...r.P.values()][0]; if(!p) return null; const s=await p.pc.getStats(); let o=null; s.forEach(x=>{ if(x.type==='candidate-pair'&&x.nominated) o=[s.get(x.localCandidateId).candidateType,s.get(x.remoteCandidateId).candidateType,x.currentRoundTripTime]; }); return o; })()'''))
    # solo con la dirección pública, como si cada uno estuviera en su casa (depende de que el router deje volver hacia dentro: si falla, no dice nada)
    for n in N: n.js("if(!window.soloP){ window.soloP=1; const f=s=>s.split('\\r\\n').filter(l=>!/^a=candidate.* typ host/.test(l)).join('\\r\\n'),d=Red.prototype._dice; Red.prototype._dice=function(i,o){ if(o.s) o={...o,s:f(o.s)}; if(o.h) o={...o,h:o.h.filter(c=>!/ typ host/.test(c.c))}; return d.call(this,i,o); }; } 1")
    c=cod(); [n.js(f'abre("{c}",{json.dumps(S)})') for n in N]; e=hasta(N,'r.dentro.length===1',12000); di('por la dirección pública',e); [n.js('r.cierra()') for n in N]; time.sleep(.5); [di('consola',n.con[:5]) for n in N if n.con]; [n.cierra() for n in N]
def carrera():
    h=open(PAG,encoding='utf8').read(); base=url(os.path.dirname(PAG))+'/'; open(T+'/equipo.html','w',encoding='utf8').write(f'<!doctype html><base href="{base}">\n<script>window.EDICION="equipo";</script>\n'+h.replace('<!doctype html>','',1)); prop=PAG
    if PRE: prop=T+'/propia.html'; pon=lambda x: x.replace("// Arranque de la página",open(PRE).read()+"\n// Arranque de la página",1); open(prop,'w',encoding='utf8').write(f'<!doctype html><base href="{base}">\n'+pon(h).replace('<!doctype html>','',1)); e_=open(T+'/equipo.html',encoding='utf8').read(); open(T+'/equipo.html','w',encoding='utf8').write(pon(e_))
    N=[Nav(url(prop)),Nav(url(T+'/equipo.html'))]; t=time.time()
    e=hasta(N,'!!window.LISTO',60000); di('abiertos',e,[n.js('[VERSION,EQUIPO,navigator.userAgent.replace(/^.*(Chrome\\/[0-9.]+).*$/,"$1"),J.M.err.slice(0,3)]') for n in N]); bots=open(AQ+'/bots.js',encoding='utf8').read()
    for i,n in enumerate(N): n.js((f'window.RED_PRUEBA={OTROS};' if OTROS else '')+bots+f'\n;J.cfg.piloto={json.dumps(["Ana","Beto"][i])}; B.nivel={json.dumps(["f","m"][i])}; J.cfg.dron="STB5"; J.cfg.enlace=true; ui.pag="linea"; ui.pinta(); 1')
    N[0].js('J.cfg.vueltas=1; ui.entraSala(codigoNuevo(),true).then(()=>1)'); c=N[0].js('J.sala.cod'); N[1].js(f'ui.entraSala({json.dumps(c)}).then(()=>1)'); e=hasta(N,'J.sala.gente.length===2&&J.sala.sinc&&!J.ocupado&&!J.sala.cargando',25000); di('en la sala',e,[n.js('J.sala.gente.map(g=>[g.nombre,Math.round(g.rtt||0)])') for n in N])
    time.sleep(3); [n.js('DI.on=true; 1') for n in N]; N[0].js('J.sala.empieza(); 1'); e=hasta(N,'!!(J.sala.C&&J.sala.C.fase==="fin")',60000); di('carrera',e,[n.js('J.sala.orden().map(o=>[J.sala.nombre_(o.id),o.n,o.X.fin&&Math.round(o.X.fin.T)])') for n in N]); R=[n.js('(()=>{ const q=J.ritmo()||{}; return {fps:+(q.fps||0).toFixed(1),lentos:q.lentos,err:(window.ERR||[]).concat(J.M.err).slice(0,3),tono:J.sala.C.T0-J.sala.off+performance.timeOrigin}; })()') for n in N]; di('ritmo',R); di('tono, ms de diferencia',round(abs(R[0]['tono']-R[1]['tono']),2))
    D=[n.js('({id:J.sala.yo,T0:J.sala.C.T0,yo:DI.yo.map(r=>r.slice(0,4)),ve:DI.ve.map(r=>[r[1],r[2],r[3],r[4]])})') for n in N]
    for i in (0,1):
        y=D[1-i]['yo']; E=[]; j=0
        for T_,*p in D[i]['ve']:
            if T_<D[i]['T0']+2000 or T_>y[-1][0]-200: continue
            while j<len(y)-2 and y[j+1][0]<T_: j+=1
            f=(T_-y[j][0])/((y[j+1][0]-y[j][0]) or 1); E.append(sum((p[k]-(y[j][k+1]+(y[j+1][k+1]-y[j][k+1])*f))**2 for k in range(3))**.5*100)
        E.sort(); di('dónde se ve al otro, cm: mediana, 95 %, peor',[round(E[int((len(E)-1)*q)],1) for q in (.5,.95,1)] if E else None)
    import base64
    for i,n in enumerate(N): open(f'{T}/carrera{i}.jpg','wb').write(base64.b64decode(n.cdp('Page.captureScreenshot',format='jpeg',quality=85)['data']))
    di('fotos',T); [di('consola',n.con[:5]) for n in N if n.con]; [n.cierra() for n in N]
for a in A: {'servicios':servicios,'carrera':carrera}[a]()
