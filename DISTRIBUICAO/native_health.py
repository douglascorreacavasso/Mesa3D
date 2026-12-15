"""Check the running local installed service; optionally exercise recent lab scenarios."""
import argparse
import json
import urllib.request

parser=argparse.ArgumentParser()
parser.add_argument('--lab',action='store_true')
args=parser.parse_args()
u='http://127.0.0.1:8862'


def post(path,data):
    r=urllib.request.Request(u+path,data=json.dumps(data).encode('utf-8'),
                             headers={'Origin':u,'Content-Type':'application/json'})
    with urllib.request.urlopen(r,timeout=15) as f:return json.load(f)


with urllib.request.urlopen(u+'/api/estado',timeout=10) as f:
    assert json.load(f)['versao']=='3.3B'
try:
    with urllib.request.urlopen(u+'/api/perfis',timeout=10) as f:
        assert json.load(f)['impressoras']
    if args.lab:
        for scenario in ('planner-runtime-collision','planner-deposition','planner-layer-support','planner-fan-cooling'):
            result=post('/api/recuperacao/laboratorio',{'cenario':scenario,'mesa':[235,235,280]})
            assert result['cenario']==scenario
            assert result['somente_simulacao'] is True and result['retomada_autorizada'] is False
            assert result['teste_aprovado'] is True, result
            print('PASS cenário do pacote instalado:',scenario)
finally:
    assert post('/api/encerrar',{})['ok']
print('Health check e encerramento seguro OK')
