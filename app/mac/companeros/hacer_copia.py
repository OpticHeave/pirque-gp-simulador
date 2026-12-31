#!/usr/bin/env python3
# Prepara el ZIP para los compañeros a partir de la aplicación: un único HTML, sin el nombre de delaCasa, con el lanzador de Windows, el LEEME, la licencia y el código.
#   python3 hacer_copia.py "…/Pirque GP.app" "…/salida.zip"
import sys,os,re,zipfile
A=os.path.join(sys.argv[1],'Contents','Resources'); Z=sys.argv[2]; D=os.path.dirname(os.path.abspath(__file__)); lee=lambda f:open(f,encoding='utf-8').read()
h=lee(os.path.join(A,'pirque.html')).replace('<script>window.EDICION="equipo";</script>\n',''); a='<script src="ajustes_motor.js"></script>'; assert h.count(a)==1; h=h.replace(a,'<script>window.EDICION="equipo";</script>'); n=0
for t in re.findall(r'<script src="(datos_\d+\.js)"></script>',h): h=h.replace(f'<script src="{t}"></script>','<script>'+lee(os.path.join(A,t))+'</script>'); n+=1
assert n and 'src="datos_' not in h
C='Pirque GP - simulador FPV/'; os.makedirs(os.path.dirname(os.path.abspath(Z)),exist_ok=True)
with zipfile.ZipFile(Z,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    z.writestr(C+'Pirque GP.html',h)
    # el LEEME va con los finales de línea y la marca que espera el Bloc de notas de Windows; en el Mac se lee igual
    z.writestr(C+'LEEME.txt','\ufeff'+lee(os.path.join(D,'LEEME.txt')).replace('\n','\r\n'))
    for f in ('ABRIR EN WINDOWS.cmd','LICENCIA (GPL-3).txt','codigo_fuente.tgz'): z.write(os.path.join(D,f),C+f)
print(Z,round(os.path.getsize(Z)/1e6,1),'MB; HTML',round(len(h)/1e6,1),'MB;',n,'ficheros de datos')
