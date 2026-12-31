"""Pasa una trazada con su mirada (trazada.py + mirada2.py) a los guiones de los vídeos: a_pelicula.py linea.json app/pelicula/linea_….js "para qué es" """
import sys,json
L=json.load(open(sys.argv[1])); S=L['salida']; q=lambda x: [[round(v,6) for v in r] for r in x]
o=dict(pista='xibalba',cam=L['cam'],T=L['T'],p=q(L['p']),v=q(L['v']),a=q(L['a']),pasos=L['pasos'],mira=[[round(v,5) for v in r] for r in L['mira']],salida=dict(T=S['T'],p=q(S['p']),v=q(S['v']),a=q(S['a']),entra=S['entra'],mira=[[round(v,5) for v in r] for r in S['mira']]))
open(sys.argv[2],'w').write('// Trazada de Xibalba en Pirque '+sys.argv[3]+' (env/trazada.py + env/mirada2.py)\nwindow.LINEA_PERSONA='+json.dumps(o,separators=(',',':'))+';\n'); print(sys.argv[2],'vuelta %.2f s'%sum(L['T']),'cámara',L['cam'])
