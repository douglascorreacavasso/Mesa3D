"""Actual external PrusaSlicer test; no mock, no connected machine."""
import base64,struct,tempfile,sys,json,argparse
from pathlib import Path
R=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument("--program-root",type=Path,default=R/"PROGRAMA");parser.add_argument("--require-embedded",action="store_true");args=parser.parse_args();sys.path.insert(0,str(args.program_root))
from prusa_local import executable,slice_model,engine_info
assert executable(),'PrusaSlicer indisponível'
if args.require_embedded: assert engine_info()['embutido'] and Path(executable()).is_relative_to(args.program_root/'motores_embutidos'),engine_info()
# Read the distributed labyrinth STL and convert to the frontend's transport convention.
b=(R/'PROGRAMA/web/testes-universais/labirinto.stl').read_bytes();n=struct.unpack_from('<I',b,80)[0];assert len(b)==84+50*n
pos=[];ix=[]
for i in range(n):
 a=struct.unpack_from('<12fH',b,84+50*i);idx=len(pos)//3
 for j in (3,6,9):
  x,y,z=a[j:j+3];pos.extend([x+110,z,-(y+110)])
 ix.extend([idx,idx+2,idx+1])
enc=lambda fmt,arr:base64.b64encode(struct.pack('<'+str(len(arr))+fmt,*arr)).decode()
folder=R/'docs'/'prusa-native-results';folder.mkdir(parents=True,exist_ok=True)
r=slice_model([{'posicoes':enc('f',pos),'indices':enc('I',ix)}],{},folder)
assert r['preflight']['aprovado_estatico'] and r['resumo']['filamento_m']>0
(folder/'report.json').write_text(json.dumps(r['preflight'],indent=2),encoding='utf8');print('PASS real PrusaSlicer',executable())
