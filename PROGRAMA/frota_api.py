"""Read-only LAN adapters; no machine commands, redirects or credential persistence."""
import ipaddress, json, http.client, ssl, datetime
from urllib.parse import urlsplit
NETWORKS=[ipaddress.ip_network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')]
ROUTES={'OctoPrint':{'identidade':'/api/version','impressora':'/api/printer','trabalho':'/api/job'},'Moonraker':{'identidade':'/printer/info','impressora':'/printer/objects/query?webhooks&extruder&heater_bed&print_stats&display_status','malha':'/printer/objects/query?bed_mesh'}}
ROUTES.update({'PrusaLink':{'identidade':'/api/version','impressora':'/api/v1/status','trabalho':'/api/v1/job'},'Duet':{'identidade':'/machine/status'},'Repetier':{'identidade':'/printer/api/?a=listPrinter','impressora':'/printer/api/?a=stateList&data=%7B%22includeHistory%22%3Afalse%7D'}})
def validate(endpoint):
    u=urlsplit(endpoint)
    if u.scheme not in ('http','https') or u.username or u.password or u.path not in ('','/') or u.query or u.fragment: raise ValueError('Use http(s)://IP-local:porta, sem caminho ou credenciais')
    ip=ipaddress.ip_address(u.hostname or '')
    if not any(ip in n for n in NETWORKS): raise ValueError('Somente IPv4 privado da rede local')
    return u

def read(u,path,key):
    cls=http.client.HTTPSConnection if u.scheme=='https' else http.client.HTTPConnection
    conn=cls(u.hostname,u.port,timeout=3)
    try:
        conn.request('GET',path,headers={'Accept':'application/json',**({'X-Api-Key':key} if key else {})})
        r=conn.getresponse(); raw=r.read(1024*1024+1)
        if r.status!=200: return {'ok':False,'http':r.status}
        if len(raw)>1024*1024: raise ValueError('Resposta excessiva')
        data=json.loads(raw)
        if isinstance(data,dict) and data.get('error'): return {'ok':False,'erro':'API rejeitou consulta'}
        def clean(v):
            if isinstance(v,dict): return {k:clean(x) for k,x in v.items() if not any(t in k.lower() for t in ('password','apikey','api_key','token','secret','session'))}
            if isinstance(v,list): return [clean(x) for x in v]
            return v
        return {'ok':True,'data':clean(data)}
    finally: conn.close()

def probe(d):
    proto=d.get('proto'); endpoint=d.get('endereco',''); key=d.get('key','')
    if proto not in ROUTES: raise ValueError('Adaptador ainda não implementado')
    if not isinstance(key,str) or len(key)>512 or '\n' in key or '\r' in key: raise ValueError('Chave inválida')
    u=validate(endpoint); result={}
    for name,path in ROUTES[proto].items():
        try: result[name]=read(u,path,key)
        except Exception as e: result[name]={'ok':False,'erro':type(e).__name__}
    return {'ok':result['identidade']['ok'] and result.get('impressora',{'ok':True})['ok'],'protocolo':proto,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'consultas':result}
