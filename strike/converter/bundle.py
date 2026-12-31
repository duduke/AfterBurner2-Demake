"""puts core.js inside page.html, so that the converter is one file that opens with a double click: bundle.py out.html"""
import sys,os
d=os.path.dirname(os.path.abspath(__file__)); rd=lambda n:open(f'{d}/{n}',encoding='utf-8').read()
c=rd('core.js'); p=rd('page.html'); assert '</script' not in c and p.count('/*CORE*/')==1
os.makedirs(os.path.dirname(sys.argv[1]) or '.',exist_ok=True); open(sys.argv[1],'w',encoding='utf-8').write(p.replace('/*CORE*/',c)); print(sys.argv[1])
