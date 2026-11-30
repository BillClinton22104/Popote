import json,os,subprocess,sys
d=os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable,os.path.join(d,'recettes.py')],check=True)
src=open(os.path.join(d,'index.html'),encoding='utf-8').read()
def data(n):
    t=open(os.path.join(d,'data',n),encoding='utf-8').read()
    json.loads(t)
    return t.replace('<','\\u003c')
out=src.replace('/*RELEVE*/',data('releve.json'),1).replace('/*RECETTES*/',data('recettes.json'),1)
os.makedirs(os.path.join(d,'docs'),exist_ok=True)
open(os.path.join(d,'docs','index.html'),'w',encoding='utf-8').write(out)
print('docs/index.html',len(out))
