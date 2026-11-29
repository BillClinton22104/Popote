import json,os
d=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(d,'index.html'),encoding='utf-8').read()
rl=open(os.path.join(d,'data','releve.json'),encoding='utf-8').read().replace('<','\\u003c')
os.makedirs(os.path.join(d,'docs'),exist_ok=True)
open(os.path.join(d,'docs','index.html'),'w',encoding='utf-8').write(src.replace('/*RELEVE*/',rl,1))
print('docs/index.html',len(src)+len(rl))
