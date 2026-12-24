"""Separa a IA que vai no pacote, copiando do Ollama instalado neste PC.

python preparar_ia.py [leve]

Antes, crie o modelo no Ollama:
  completo: "braz", a partir de qwen3:8b, com num_ctx 8192 e temperature 0.6
  leve: "braz-leve", a partir de qwen3:4b-instruct, com num_ctx 6144 e temperature 0.5
"""
import json,os,shutil,sys
from pathlib import Path
leve='leve' in sys.argv; dest=Path(__file__).resolve().parent/'pacote'/('montagem-leve' if leve else 'montagem')/'ia'; H=Path.home(); O=Path(os.environ['LOCALAPPDATA'])/'Programs/Ollama'; M=H/'.ollama/models'
dest.mkdir(parents=True,exist_ok=True); shutil.copy2(O/'ollama.exe',dest)
L=dest/'lib/ollama'; L.mkdir(parents=True,exist_ok=True)
for p in (O/'lib/ollama').iterdir():
    if p.is_file(): shutil.copy2(p,L/p.name)
    elif p.name=='vulkan': shutil.copytree(p,L/p.name,dirs_exist_ok=True)
cam='manifests-v2/ollama.com/library/braz'; man=M/cam.replace('/braz','/braz-leve' if leve else '/braz')/'latest'; bruto=man.read_bytes(); j=json.loads(bruto)
d=dest/'modelos'/cam; d.mkdir(parents=True,exist_ok=True); (d/'latest').write_bytes(bruto)
b=dest/'modelos/blobs'; b.mkdir(exist_ok=True)
import hashlib
proprio='sha256-'+hashlib.sha256(bruto).hexdigest()
if (M/'blobs'/proprio).exists(): (b/proprio).write_bytes(bruto)
for c in [j['config'],*j['layers']]:
    n=c['digest'].replace(':','-'); print(c['mediaType'].split('.')[-1],c['size'])
    if not (b/n).exists(): os.link(M/'blobs'/n,b/n)
tam=lambda q:sum(f.stat().st_size for f in q.rglob('*') if f.is_file())/1e6
print('programa MB',round(tam(dest)-tam(dest/'modelos')),'modelo MB',round(tam(dest/'modelos')))
