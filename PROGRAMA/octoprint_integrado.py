"""Mesa3D R8: contrato OctoPrint local separado. Não importa código OctoPrint.
Somente localhost; nenhuma porta serial, firmware ou ação automática fora do gate iniciado pelo usuário.
"""
import hashlib,json,math,os,re,threading,time,uuid
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler
from urllib.parse import quote
from parada_local import NoRedirect,load_key
from gcode_preflight import audit,parse_parameters
from printer_setup import reported_xyz
from motores_embutidos.octoprint_motriz import estado as MEstado, progresso as MProgresso, temperatura as MTemperatura

LIMIT=20_000_000
ACTIVE={'printing','paused'}
TRANSITIONS={'starting','pausing','resuming','cancelling','canceling','finishing'}
ID=re.compile(r'^[a-f0-9]{12}_[a-f0-9]{12}\.gcode$')
def number(v,lo,hi):
    return type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi
def sha(b):return hashlib.sha256(b).hexdigest()
def parse_line(line):
    m=re.fullmatch(r'([GMT]\d+)\b(.*)',line.split(';',1)[0].strip().upper())
    return (m[1],parse_parameters(m[1],m[2])) if m and m[1] not in ('M117','M118') else (None,{})
def prepare_gate(text,mesa):
    """Preserva trajetória original. Somente duas esperas no cabeçalho viram alvos + gate host.
    Pré-voo original obrigatório, positivo E antes do gate proibido, identidade e offsets em bytes.
    """
    a=audit(text,mesa)
    if not a['aprovado_estatico']:raise ValueError('Pré-checagem original falhou; não preparar: '+str(a['alertas'][:3]))
    lines=text.splitlines(); waits={};first=None;relative=False;layer_expected=0
    for i,line in enumerate(lines):
        cmd,pars=parse_line(line)
        if cmd in ('G90','G91'):relative=False
        elif cmd=='M83':relative=True
        elif cmd=='M82':raise ValueError('Gate exige SCAN3D em extrusão relativa.')
        elif cmd in ('G0','G1') and pars.get('E',0)>0:
            if not relative:raise ValueError('Extrusão relativa não comprovada.')
            if first is None:first=i
        if cmd in ('M109','M190'):
            if first is not None or cmd in waits or set(pars)!={'S'}:raise ValueError('Espera térmica não suportada no gate; preserve o original.')
            waits[cmd]=(i,pars['S'])
    if first is None or set(waits)!={'M109','M190'}:raise ValueError('Cabeçalho sem o par de esperas conhecido.')
    ni,n=waits['M109'];bi,b=waits['M190'];end=max(ni,bi)
    if not number(n,170,250) or not number(b,0,100) or n!=int(n) or b!=int(b) or end>=first:raise ValueError('Alvo térmico ou posição do gate inválidos.')
    # Rejeitar qualquer mudança de alvos entre o gate e a primeira extrusão.
    for line in lines[end+1:first]:
        cmd,pr=parse_line(line)
        if cmd in {'M104','M140','G28','G91'}:raise ValueError('Mudança de estado entre gate e extrusão.')
    chosen=[]
    for i,line in enumerate(lines):
        if i==ni:chosen.append('M104 S'+str(int(n))+' ; Mesa3D gate: alvo do bico')
        elif i==bi:chosen.append('M140 S'+str(int(b))+' ; Mesa3D gate: alvo da mesa')
        else:chosen.append(line)
        if i==end:chosen+=['M400 ; Mesa3D: sincroniza antes do gate','; Mesa3D: arquivo exclusivo OctoPrint, supervisão obrigatória','@pause']
    prepared=('\n'.join(chosen)+'\n').encode('utf-8')
    if len(prepared)>LIMIT:raise ValueError('Arquivo do gate excede limite.')
    offsets=[];pos=0;dfirst=None;gate=None
    for line in chosen:
        if line=='@pause':gate=pos
        cmd,pr=parse_line(line)
        if cmd in ('G0','G1') and pr.get('E',0)>0 and dfirst is None:dfirst=pos
        tag=re.fullmatch(r';LAYER:(\d+)',line.strip())
        if tag:
            layer=int(tag[1])
            if layer!=layer_expected:raise ValueError('Marcadores de camada não sequenciais.')
            layer_expected+=1;offsets.append(pos)
        pos+=len((line+'\n').encode('utf-8'))
    if gate is None or dfirst is None or gate>=dfirst or not offsets:raise ValueError('Gate ou camadas não verificáveis.')
    return prepared,dict(source_sha256=sha(text.encode()),sha256=sha(prepared),size=len(prepared),nozzle=n,bed=b,first_e=dfirst,gate_offset=gate,layer_offsets=offsets,audit=a,scope='Candidato OctoPrint-only; nunca USB ou SD.')
class Transport:
    """Lista fechada de rotas e credencial DPAPI somente no processo backend."""
    def __init__(self,dados,opener=None,key_loader=None):
        self.dados=dados;self.opener=opener or build_opener(ProxyHandler({}),NoRedirect());self.key_loader=key_loader or load_key
    def key(self):return self.key_loader(self.dados)
    def _request(self,path,body=None,ctype='application/json',limit=1024*1024):
        key=self.key()
        if not key:raise ValueError('OctoPrint não configurado (credencial local ausente).')
        request=Request('http://127.0.0.1:5000'+path,data=body,headers={'X-Api-Key':key,'Content-Type':ctype,'Accept':'application/json'},method='POST' if body is not None else 'GET')
        with self.opener.open(request,timeout=4) as r:
            raw=r.read(limit+1)
            if len(raw)>limit:raise ValueError('Resposta excede limite.')
            return r.status,raw
    def get(self,name):
        if name not in ('connection','job','printer'):raise ValueError('Rota de leitura inválida.')
        status,raw=self._request('/api/'+name)
        if status!=200:raise ValueError('Resposta não confirmada.')
        d=json.loads(raw)
        if not isinstance(d,dict):raise ValueError('Resposta inválida.')
        return d
    def command(self,name,body):
        if name=='job':
            if body not in ({'command':'start'},{'command':'cancel'},{'command':'pause','action':'pause'},{'command':'pause','action':'resume'}):raise ValueError('Comando inválido.')
        elif name=='connection':
            if body.get('command') not in ('connect','disconnect') or set(body)-{'command','port','baudrate','printerProfile','save','autoconnect'}:raise ValueError('Conexão inválida.')
        else:raise ValueError('Rota inválida.')
        status,_=self._request('/api/'+name,json.dumps(body).encode(),limit=65536)
        return status==204
    def _name(self,name):
        if not isinstance(name,str) or not ID.fullmatch(name):raise ValueError('Nome remoto inválido.')
        return quote(name,safe='')
    def upload(self,name,data):
        name=self._name(name)
        if len(data)>LIMIT:raise ValueError('Arquivo excede limite.')
        boundary='mesa3d-'+uuid.uuid4().hex
        body=(f'--{boundary}\r\nContent-Disposition: form-data; name="select"\r\n\r\nfalse\r\n'
              f'--{boundary}\r\nContent-Disposition: form-data; name="print"\r\n\r\nfalse\r\n'
              f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+data+f'\r\n--{boundary}--\r\n'.encode()
        status,raw=self._request('/api/files/local',body,'multipart/form-data; boundary='+boundary)
        return status==201
    def download(self,name):
        status,data=self._request('/downloads/files/local/'+self._name(name),limit=LIMIT)
        if status!=200:raise ValueError('Arquivo remoto não verificável.')
        return data
    def select(self,name):
        status,_=self._request('/api/files/local/'+self._name(name),b'{"command":"select","print":false}')
        return status==204
def snapshot(transport):
    c=transport.get('connection');j=transport.get('job')
    current=c.get('current') or {};state=str(j.get('state','')).strip().lower()
    if state not in ACTIVE|TRANSITIONS|{'operational','offline','closed','disconnected','error','connecting'}:state='unknown'
    file=(j.get('job') or {}).get('file') or {};progress=j.get('progress') or {}
    temps={};classification={"consistente":False,"motivo":"flags indisponíveis"}
    try:
        p=transport.get('printer')
        classification=MEstado.executar({"dados":{"state":state,"flags":(p.get("state") or {}).get("flags")}}, {})
        for k,v in (p.get('temperature') or {}).items():
            if k=='bed' or k=='chamber' or re.fullmatch('tool[0-9]+',k):
                if isinstance(v,dict) and number(v.get('actual'),-50,500) and number(v.get('target'),0,500):temps[k]={'actual':v['actual'],'target':v['target']}
    except Exception:pass
    opts=c.get('options') or {}
    return {'state':state,'connection':str(current.get('state','unknown'))[:100],'port':str(current.get('port') or '')[:100],
            'file':{k:file.get(k) for k in ('name','path','origin','size')},'progress':{k:(progress.get(k) if number(progress.get(k),0,100 if k=='completion' else 1e10) else None) for k in ('completion','filepos','printTime','printTimeLeft')},'temperature':temps,'observed':time.time(),'motriz_state':classification,
            'ports':[n for n in opts.get('ports',[]) if isinstance(n,str) and len(n)<100][:30],'baudrates':[n for n in opts.get('baudrates',[]) if type(n)==int and 0<n<=2000000][:30]}
def same(s,r):
    f=s.get('file',{});return (f.get('path') or f.get('name'))==r['name'] and f.get('origin')=='local' and f.get('size')==r['size']
def thermal(s,r,tol=2):
    t=s.get('temperature',{});a=t.get('tool0',{});b=t.get('bed',{})
    return all(number(v.get('actual'),-50,500) and v.get('target')==target and (not target or abs(v['actual']-target)<=tol) for v,target in ((a,r['nozzle']),(b,r['bed'])))
def targets_zero(s):
    t=s.get('temperature',{})
    return {'tool0','bed'}<=set(t) and all(v.get('target')==0 for v in t.values())
class Controller:
    def __init__(self,dados,usb,transport=None,clock=time.monotonic,sleep=time.sleep,spawn=True):
        self.base=Path(dados)/'octoprint-integrado';self.base.mkdir(exist_ok=True,parents=True);self.art=self.base/'artefatos';self.art.mkdir(exist_ok=True)
        self.transport=transport or Transport(dados);self.usb=usb;self.clock=clock;self.sleep=sleep;self.spawn=spawn;self.lock=threading.RLock()
        self.statefile=self.base/'state.json';self.data={'mode':False,'queue':[],'calibration':{},'quality_history':[]}
        if self.statefile.is_file():
            d=json.loads(self.statefile.read_text('utf-8'))
            if not isinstance(d,dict) or not isinstance(d.get('queue'),list) or not isinstance(d.get('calibration'),dict) or type(d.get('mode'))!=bool:raise ValueError('Estado R8 inválido.')
            self.data=d;self.data.setdefault('quality_history',[])
        self.run=None;self.message='Controle R8: nenhuma ação automática após reiniciar.';self.last=None
    def _save(self):
        tmp=self.base/('state-'+uuid.uuid4().hex+'.tmp');tmp.write_text(json.dumps(self.data,ensure_ascii=False,indent=2),encoding='utf-8');os.replace(tmp,self.statefile)
    def usb_claimed(self):
        try:s=self.usb();return s.get('conectado') is True or s.get('imprimindo') is True
        except Exception:return True
    def _fresh(self):return snapshot(self.transport)
    def _exclusive(self):
        if not self.data['mode'] or self.usb_claimed():raise ValueError('Selecione OctoPrint e desconecte a USB da Mesa3D.')
    def mode(self):return self.data['mode']
    def usb_gate(self):
        if self.mode():return {'blocked':True,'state':'octoprint_mode','reason':'Modo OctoPrint selecionado; libere sua conexão antes de selecionar USB direto.'}
        try:
            if not self.transport.key():return {'blocked':False,'state':'not_configured','reason':'OctoPrint não configurado.'}
            c=self.transport.get('connection')
            state=str((c.get('current') or {}).get('state','')).strip().lower()
            if state in ('offline','closed','disconnected'):return {'blocked':False,'state':'released','reason':'OctoPrint informou conexão liberada.'}
            return {'blocked':True,'state':'not_released','reason':'OctoPrint respondeu, mas a conexão não foi confirmada como liberada. Revise o controlador.'}
        except Exception:
            return {'blocked':True,'state':'unavailable','reason':'Não foi possível confirmar a conexão do OctoPrint (serviço não responde ou leitura falhou). Nenhum proprietário remoto foi comprovado. Confirme que todos os outros controladores estão fechados e selecione USB direto.'}
    def block_usb(self):return self.usb_gate()['blocked']
    def configure(self,d):
        with self.lock:
            if d.get('confirmado') is not True or type(d.get('ativo'))!=bool or self.usb_claimed():raise ValueError('Confirme modo e desconecte USB primeiro.')
            if self.run:raise ValueError('Trabalho supervisionado ativo; não troque de modo.')
            s=self._fresh()
            if s['state'] not in ('operational','offline','closed','disconnected'):raise ValueError('Aguarde o fim do trabalho.')
            if not d['ativo'] and s['state'] not in ('offline','closed','disconnected'):raise ValueError('Desconecte o OctoPrint antes de habilitar USB.')
            self.data['mode']=d['ativo'];self._save();return self.status()
    def prepare(self,text,mesa,d):
        with self.lock:
            if not d.get('confirmado') is True:raise ValueError('Confirme a preparação do fatiamento atual.')
            if len(self.data['queue'])>=30:raise ValueError('Fila local cheia (30).')
            raw,m=prepare_gate(text,mesa);name=m['sha256'][:12]+'_'+uuid.uuid4().hex[:12]+'.gcode'
            p=self.art/name;p.write_bytes(raw)
            r={**m,'name':name,'id':uuid.uuid4().hex,'label':str(d.get('nome','Peça'))[:100],'stage':'prepared','at':time.time()}
            self.data['queue'].append(r);self._save();return self.public(r)
    def item(self,d):
        r=next((r for r in self.data['queue'] if r['id']==d.get('id')),None)
        if not r or not ID.fullmatch(r['name']):raise ValueError('Item da fila inválido.')
        return r
    def public(self,r):return {k:r[k] for k in ('name','id','label','stage','sha256','size','nozzle','bed','at')}|{'layers':len(r['layer_offsets']),'quality':r.get('quality','pendente')}
    def raw(self,r):
        raw=(self.art/r['name']).read_bytes()
        if len(raw)!=r['size'] or sha(raw)!=r['sha256']:raise ValueError('Artefato local alterado.')
        return raw
    def remote(self,r):
        if sha(self.transport.download(r['name']))!=r['sha256']:raise ValueError('SHA remoto não coincide.')
    def idle(self):
        self._exclusive()
        if self.run:raise ValueError('Trabalho supervisionado em andamento.')
        s=self._fresh()
        if s['state']!='operational' or s.get('motriz_state',{}).get('consistente') is not True:raise ValueError('OctoPrint não está operacional e coerente (flags/estado).')
        return s
    def action(self,d):
        with self.lock:
            a=d.get('acao')
            if d.get('confirmado') is not True:raise ValueError('Confirmação explícita necessária.')
            if a=='feedback':
                r=self.item(d)
                if r['stage'] not in ('completed','cancelled','needs_review'):raise ValueError('Registre avaliação física depois da tentativa.')
                result=d.get('resultado');note=d.get('nota','')
                if result not in ('aprovada','reprovada','inconclusiva') or not isinstance(note,str) or len(note)>1000:raise ValueError('Avaliação inválida.')
                entry={'item':r['id'],'arquivo':r['name'],'resultado':result,'nota':note,'controller_stage':r['stage'],'at':time.time(),'sha256':r['sha256']}
                if len(self.data['quality_history'])>=10000:raise ValueError('Histórico atingiu o limite; exporte os recibos antes de adicionar.')
                self.data['quality_history'].append(entry);r['quality']=result;self._save()
                return {'ok':True,'message':'Avaliação física registrada separadamente.'}
            if a=='remove':
                r=self.item(d)
                if self.run and self.run['id']==r['id']:raise ValueError('Trabalho ativo.')
                self.data['queue'].remove(r);self._save();return {'ok':True,'message':'Retirado da fila local; arquivo preservado.'}
            if a in ('connect','disconnect'):
                self._exclusive()
                if self.run:raise ValueError('Trabalho ativo.')
                s=self._fresh()
                if a=='connect':
                    if s['state'] not in ('offline','closed','disconnected') or d.get('port') not in s['ports'] or d.get('baudrate') not in s['baudrates']:raise ValueError('Escolha os parâmetros disponíveis; não reconecte automaticamente.')
                    body={'command':'connect','port':d['port'],'baudrate':d['baudrate'],'save':False,'autoconnect':False}
                else:
                    if s['state']!='operational':raise ValueError('Não desconecte trabalho ativo.')
                    body={'command':'disconnect'}
                if not self.transport.command('connection',body):raise ValueError('Conexão não confirmada.')
                return {'ok':True,'message':'Solicitação aceita; confira estado real.'}
            r=self.item(d)
            if a in ('upload','select','start'):
                s=self.idle();local=self.raw(r)
                if a=='upload':
                    if r['stage']!='prepared':raise ValueError('Envio único; verifique o recibo existente.')
                    # Marcar tentativa ANTES do POST; resultado ambíguo nunca repete.
                    r['stage']='upload_attempted';self._save()
                    if not self.transport.upload(r['name'],local):raise ValueError('Upload não confirmado, não repita automaticamente.')
                    self.remote(r);r['stage']='uploaded'
                elif a=='select':
                    if r['stage'] not in ('uploaded','selected'):raise ValueError('Envie e confira primeiro.')
                    self.remote(r)
                    if not self.transport.select(r['name']):raise ValueError('Seleção não confirmada.')
                    if not same(self._fresh(),r):raise ValueError('Arquivo selecionado não confirmado.')
                    r['stage']='selected'
                else:
                    if r['stage']!='selected' or not same(s,r) or any(d.get(k) is not True for k in ('area_livre','supervisao','perfil_confirmado')):
                        raise ValueError('Confirme arquivo, perfil, área livre e supervisão presencial.')
                    self.remote(r);r['stage']='start_attempted';self._save()
                    self.run={'id':r['id'],'deadline':self.clock()+360,'stable':0,'released':False,'cancelled':False,'last_pos':None,'last_change':self.clock(),'cancel_sent':False,'started':self.clock(),'seen_active':False,'prior_progress':None,'progress_motriz':None,'series':{},'temperature_motriz':{}}
                    try:
                        if not self.transport.command('job',{'command':'start'}):raise ValueError('Início não confirmado.')
                    except Exception:
                        self.run=None;self.message='Início incerto, NÃO envie de novo; confira OctoPrint.';raise
                    r['stage']='supervised';self.message='Início aceito; supervisão do gate térmico em curso.'
                    if self.spawn:threading.Thread(target=self._worker,daemon=True).start()
                self._save();return {'ok':True,'item':self.public(r),'message':self.message if a=='start' else 'Etapa confirmada; impressão não iniciada.'}
            self._exclusive();s=self._fresh()
            if not self.run or self.run['id']!=r['id'] or not same(s,r):raise ValueError('Trabalho/identidade não confirmados.')
            if a=='cancel':return self._cancel(r,s)
            if self.run['cancelled']:raise ValueError('Cancelamento em andamento: retomada bloqueada.')
            if a=='pause' and s['state']=='printing' and self.run['released']:
                ok=self.transport.command('job',{'command':'pause','action':'pause'})
            elif a=='resume' and s['state']=='paused' and self.run['released'] and thermal(s,r,tol=3):
                ok=self.transport.command('job',{'command':'pause','action':'resume'})
            else:raise ValueError('Estado incompatível ou gate em curso.')
            return {'ok':ok,'message':'Pedido aceito; consulte telemetria.'}
    def _cancel(self,r,s):
        if not self.run or self.run.get('cancel_sent') or not same(s,r) or s['state'] not in ACTIVE:raise ValueError('Cancelamento não enviado: estado/identidade mudou.')
        self.run['cancelled']=True;self.run['cancel_sent']=True
        self.message='Solicitação de cancelamento; não haverá retomada automática.'
        try:accepted=self.transport.command('job',{'command':'cancel'})
        except Exception:accepted=False
        for _ in range(4):
            try:
                x=self._fresh()
                if x['state']=='operational' and targets_zero(x):
                    self.message='Cancelamento verificado: estado operacional e alvos zerados; temperatura física ainda pode estar alta.'
                    r['stage']='cancelled';self.run=None;self._save()
                    return {'ok':accepted,'confirmed':True,'message':self.message}
            except Exception:pass
            self.sleep(.5)
        self.message='Parada NÃO confirmada; confira OctoPrint/impressora. Se continuar aquecendo, desligue pelo interruptor.'
        return {'ok':accepted,'confirmed':False,'message':self.message}
    def legacy_stop(self,d,stop):
        with self.lock:
            if self.run and d.get('target')=='octoprint':
                r=self.item(self.run);s=self._fresh();return self._cancel(r,s)
            return stop.cancel(d)
    def step(self):
        with self.lock:
            if not self.run:return False
            q=self.run;r=self.item(q)
            try:s=self._fresh();self.last=s
            except Exception:
                self.message='Telemetria indisponível; supervisão não confirmada. Confira a impressora.'
                if not q['released'] and self.clock()>q['deadline']:q['cancelled']=True
                return True
            if s['state']=='operational':
                if not q['seen_active'] and self.clock()-q['started']<=15 and same(s,r):
                    self.message='Aguardando confirmação de início; nenhuma repetição enviada.';return True
                if q['cancelled'] and targets_zero(s):r['stage']='cancelled';self.message='Parada confirmada: operacional, alvos zerados.'
                elif q['released'] and s['progress']['completion']==100 and targets_zero(s) and same(s,r):r['stage']='completed';self.message='Controlador concluiu; qualidade física não verificada.'
                else:r['stage']='needs_review';self.message='Trabalho terminou sem recibo inequívoco; confira a máquina.'
                self.run=None;self._save();return False
            if s['state'] in ACTIVE|TRANSITIONS:q['seen_active']=True
            if not same(s,r):
                self.message='Arquivo/identidade divergente. Não mover, não retomar, não cancelar trabalho alheio.'
                self.run=None;r['stage']='needs_review';self._save();return False
            if q['cancelled']:
                if not q['cancel_sent'] and s['state'] in ACTIVE:self._cancel(r,s)
                return bool(self.run)
            pos=s['progress']['filepos']
            for key,v in s['temperature'].items():
                a=q['series'].setdefault(key,[])
                a.append({"t":s['observed'],"actual":v['actual'],"target":v['target']})
                if len(a)>60:del a[:-60]
                if len(a)>=2:q['temperature_motriz'][key]=MTemperatura.executar({"dados":{"pontos":a}}, {})
            if type(pos) is int:
                reading={'id':r['sha256'],'pos':pos,'total':r['size'],'t':s['observed']}
                if q['prior_progress']:
                    q['progress_motriz']=MProgresso.executar({"dados":{"anterior":q['prior_progress'],"atual":reading}}, {})
                q['prior_progress']=reading
            if not q['released']:
                if self.clock()>q['deadline'] or (pos is not None and pos>r['first_e']):
                    self.message='Tempo limite ou avanço indevido antes do gate.'
                    if s['state'] in ACTIVE:self._cancel(r,s)
                    else:q['cancelled']=True
                    return bool(self.run)
                if s['state']=='paused' and pos is not None and r['gate_offset']<=pos<=r['first_e'] and s.get('motriz_state',{}).get('consistente') is True and thermal(s,r):
                    q['stable']+=1
                else:q['stable']=0
                stable_series=all(not MTemperatura.executar({"dados":{"pontos":q['series'].get(k,[])[-3:]}},{}).get("alvo_alterado",True) for k in ('tool0','bed'))
                if q['stable']>=3 and stable_series:
                    # Marcar intenção antes de transmissão, jamais repetir.
                    q['released']=True
                    try:
                        if not self.transport.command('job',{'command':'pause','action':'resume'}):raise ValueError()
                        self.message='Gate térmico liberado após três leituras; confira primeira camada.'
                    except Exception:
                        q['cancelled']=True;self.message='Retomada incerta; não repetir. Verifique a impressora.'
                else:self.message='Aguardando pausa segura e três leituras estáveis antes da extrusão.'
            elif s['state'] in ('offline','closed','disconnected','error','unknown'):
                self.message='Controle perdido; confira a máquina. Nenhuma retomada automática.';r['stage']='needs_review';self.run=None;self._save();return False
            elif s['state']=='printing':
                if q['progress_motriz'] and q['progress_motriz'].get('status')=='regressao':self.message='Alerta: regressão de posição detectada pelo MOTRIZ; confira andamento.'
                elif pos!=q['last_pos'] and pos is not None and (q['last_pos'] is None or (q['progress_motriz'] or {}).get('status')=='avanco'):q['last_pos']=pos;q['last_change']=self.clock()
                elif self.clock()-q['last_change']>120:self.message='Alerta: avanço G-code estagnado há mais de 120 s; confira estado/temperatura (não significa falha física).'
            return True
    def _worker(self):
        while self.step():self.sleep(3)
    def status(self):
        with self.lock:
            if not self.mode():s={'state':'not_enabled','connection':'não habilitado','file':{},'temperature':{},'progress':{},'ports':[],'baudrates':[]}
            else:
                try:s=self._fresh()
                except Exception:s={'state':'unknown','connection':'sem leitura confiável','file':{},'temperature':{},'progress':{},'ports':[],'baudrates':[]}
            r=next((r for r in self.data['queue'] if self.run and self.run['id']==r['id']),None)
            p=s.get('progress',{}).get('filepos')
            layer=None
            if r and same(s,r) and p is not None:
                layer=sum(offset<=p for offset in r['layer_offsets'])
            return {'mode':self.mode(),'usb_claimed':self.usb_claimed(),'telemetry':s,'queue':[self.public(r) for r in self.data['queue']],
                    'active':self.run['id'] if self.run else None,'gate':('cancelling' if self.run['cancelled'] else 'released' if self.run['released'] else 'waiting') if self.run else None,'layer_estimate':layer,
                    'message':self.message,'calibration':self.data['calibration'],'quality_history':self.data['quality_history'][-30:], 'motriz':{'state':s.get('motriz_state'), 'progress':self.run.get('progress_motriz') if self.run else None,'temperature':self.run.get('temperature_motriz') if self.run else {}}}
    def calibration(self,d):
        with self.lock:
            if d.get('confirmado') is not True or d.get('calibre_conhecido') is not True or d.get('bico_frio') is not True or d.get('superficie_integra') is not True:raise ValueError('Confirme calibre, bico frio e superfície íntegra.')
            s=self.idle()
            if not targets_zero(s) or any(v['actual']>50 for v in s['temperature'].values()):raise ValueError('Aquecedores desligados e bico frio exigidos.')
            profile=d.get('perfil','');raw=d.get('m114','');thick=d.get('espessura')
            if not isinstance(profile,str) or not 1<=len(profile)<=100 or re.search(r'[\x00-\x1f]',profile) or not isinstance(raw,str) or len(raw)>2000 or not number(thick,.02,1.0):raise ValueError('Perfil, resposta M114 ou espessura inválidos.')
            xyz=reported_xyz(raw.splitlines())
            if not all(number(v,0,1000) for v in xyz) or xyz[2]>10:raise ValueError('Posição lógica da medição fora de intervalo.')
            candidate=round(xyz[2]-thick,4)
            if abs(candidate)>3:raise ValueError('Correção acima de 3 mm; revise nivelamento e origem.')
            report={'perfil':profile,'reported_xyz_mm':xyz,'espessura_mm':thick,'referencia_logica_mm':candidate,'at':time.time(),'scope':'M114 informado pelo operador; referência lógica, não sensor absoluto. Não altera firmware nem o perfil automaticamente.'}
            self.data['calibration'][profile]=report;self._save();return report
