#!/usr/bin/env python3
# Prepara la web de GitHub Pages (rama gh-pages) a partir de «Pirque GP.html»:   python3 app/web/hacer_web.py "Pirque GP.html" CARPETA
import sys,os,shutil
D=os.path.dirname(os.path.abspath(__file__)); h=open(sys.argv[1],encoding='utf-8').read(); a='<meta charset="utf-8">'; i=h.index(a)+len(a); os.makedirs(sys.argv[2],exist_ok=True)
open(os.path.join(sys.argv[2],'index.html'),'w',encoding='utf-8').write(h[:i]+open(D+'/cabeza.html',encoding='utf-8').read()+h[i:]); shutil.copy(D+'/vista.jpg',sys.argv[2])
