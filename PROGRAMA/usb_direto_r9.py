"""Native Mesa3D single-owner Marlin spooler. No OctoPrint dependency.
No automatic reconnect/replay. Thermal confirmation is controller telemetry, not a safety sensor."""
import re,time,math,threading,hashlib
from dataclasses import dataclass
import gcode_preflight as GP

_RX_RESEND=re.compile(r'^(?:Resend\s*:\s*|rs\s+(?:N\s*)?)(\d+)\s*$',re.I)
_RX_ACK=re.compile(r'^ok(?:\s|$)',re.I)
_RX_N=re.compile(r'\bN\s*(\d+)\b',re.I)
_RX_TEMP=re.compile(r'(?:^|\s)T(?:0)?:\s*([-+\d.]+)\s*/\s*([-+\d.]+).*?\bB:\s*([-+\d.]+)\s*/\s*([-+\d.]+)',re.I)
_RX_PROTOCOL=re.compile(r'^(?:Error:\s*(?:Line Number|checksum|No Checksum|No Line Number)|echo:\s*Error:.*(?:Line Number|checksum))',re.I)
_RX_FAULT=re.compile(r'^(?:Error\b|!!|unknown command\b|echo:\s*(?:unknown command|error)|start\s*$|echo:Marlin)',re.I)

def packet(n,cmd):
    raw=f'N{n} {cmd}'
    b=raw.encode('ascii');cs=0
    for v in b:cs^=v
    return f'{raw}*{cs}\n'

def temp(line):
    m=_RX_TEMP.search(str(line))
    if not m:return None
    try:a,b,c,d=map(float,m.groups())
    except ValueError:return None
    if not all(math.isfinite(x) for x in (a,b,c,d)):return None
    return {'nozzle':{'actual':a,'target':b},'bed':{'actual':c,'target':d}}

@dataclass(frozen=True)
class Entry:
    cmd:str
    source:int
    layer:int|None

def normalizar_telemetria(text, mesa, info=None):
    """Only known, explicitly unsupported progress telemetry. No replay/fault bypass."""
    original=GP.audit(text,mesa)
    if not original['aprovado_estatico']:
        raise ValueError('Preflight USB: '+ '; '.join(x['erro'] for x in original['alertas'][:4]))
    info=info or {}; caps=info.get('firmware_capacidades',{})
    trusted=(info.get('firmware')=='Marlin' and info.get('m115_ack') is True
             and info.get('firmware_capacidades_origem')=='declaracoes_m115'
             and not info.get('firmware_conflito')
             and 'PROGRESS' not in info.get('firmware_capacidades_conflitantes',[]))
    cap=caps.get('PROGRESS') if trusted and isinstance(caps,dict) else None
    cap=cap if type(cap) is int and cap in (0,1) else None
    raw_lines=text.splitlines(keepends=True); kept=[]; removed=[]; others=[]
    for n,raw in enumerate(raw_lines,1):
        raw_command=raw.split(';',1)[0].strip()
        command=raw_command.upper()
        m=re.fullmatch(r'M73\b(.*)',command)
        if not m:
            kept.append(raw);others.append(raw);continue
        a=GP.parse_parameters('M73',m.group(1))
        if not a or any(v!=int(v) for v in a.values()) or not 0<=a.get('P',0)<=100:
            raise ValueError(f'Linha {n}: M73 requer P/R inteiros, P entre 0 e 100; não suprimir sintaxe ambígua.')
        if not raw_command.isascii() or len(raw_command)>180 or '*' in raw_command:
            raise ValueError(f'Linha {n}: M73 inválido; não suprimir.')
        if cap is None:
            raise ValueError(f'Linha {n}: M73 presente sem declaração M115 PROGRESS válida; revise o arquivo. Nenhum envio.')
        if cap==1:
            kept.append(raw);others.append(raw);continue
        removed.append({'linha_fonte':n,'comando':command,'motivo':'M115 Cap:PROGRESS:0; somente telemetria opcional'})
        # Keep line slots and all other bytes, including CRLF.
        kept.append(raw[len(raw.rstrip('\r\n')):])
    normalized=''.join(kept);report=GP.audit(normalized,mesa)
    if not report['aprovado_estatico'] or any(report[k]!=v for k,v in original.items() if k!='sha256'):
        raise ValueError('Normalização mudou o preflight físico; envio bloqueado.')
    payload=dict(sha256_origem=original['sha256'],sha256_normalizado=report['sha256'],
        escopo_sha256='texto G-code UTF-8 recebido, sem alteração de linhas não M73',
        capability_progress=cap,origem_capacidade='M115 confirmado' if cap is not None else 'não declarado/conflitante',
        suprimidos=removed,total_suprimidos=len(removed),
        sha256_linhas_preservadas=hashlib.sha256(''.join(others).encode('utf8')).hexdigest(),
        linhas_preservadas_byte_exatas=True,preflight_fisico_identico=True,
        depositos=report['depositos'],primeiro_z_mm=report['primeiro_z_mm'],
        pico_bico=report['pico_bico'],pico_mesa=report['pico_mesa'])
    if removed:
        # Bind acknowledgement to the actual input, rewritten bytes, and reported connection identity.
        identity=str(info.get('porta',''))+'|'+str(info.get('baud',''))+'|'+str(info.get('firmware_declarado',''))
        payload['confirmacao_sha256']=hashlib.sha256(('mesa3d-compat/1|'+original['sha256']+'|'+report['sha256']+'|'+identity+'|PROGRESS:0').encode()).hexdigest()
    else:payload['confirmacao_sha256']=None
    report['compatibilidade_usb']=payload
    return normalized,report

def plan(text,mesa,info=None,return_text=False):
    normalized,report=normalizar_telemetria(text,mesa,info)
    entries=[];layer=None
    for n,raw in enumerate(normalized.splitlines(),1):
        m=re.match(r'^\s*;\s*LAYER\s*:\s*(\d+)\s*$',raw,re.I)
        if m:layer=int(m.group(1))+1
        cmd=raw.split(';',1)[0].strip()
        if not cmd:continue
        if not cmd.isascii() or len(cmd)>180 or '*' in cmd:raise ValueError(f'Linha {n}: comando sem numeração deve ser ASCII e <=180 caracteres.')
        entries.append(Entry(cmd,n,layer))
    return (entries,report,normalized) if return_text else (entries,report)

class StreamError(RuntimeError):pass
class NativeStream:
    def __init__(self,port,still_owned,update=lambda d:None,log=lambda s:None,clock=time.monotonic,sleep=time.sleep,ack_timeout=30,thermal_timeout=360,pause_timeout=300):
        self.port=port;self.still_owned=still_owned;self.update=update;self.log=log;self.clock=clock;self.sleep=sleep;self.ack_timeout=ack_timeout;self.thermal_timeout=thermal_timeout;self.pause_timeout=pause_timeout
        self.n=1;self.synced=True;self.pending=False;self.last_advanced=False;self.cancel=threading.Event();self.pause=threading.Event();self.kill=threading.Event();self.last_temp=None;self.last_temp_at=None;self.stopped=False;self.thermal_confirmed=False;self.last_ack=self.clock();self.expected_nozzle=None;self.expected_bed=None
    def check(self):
        if not self.still_owned():self.synced=False;raise StreamError('Conexão mudou; nenhuma ação enviada à porta substituta.')
        if self.kill.is_set():self.synced=False;raise StreamError('Parada de emergência solicitada.')
    def wire(self,raw):
        self.check()
        if self.port.escrever(raw)!=len(raw.encode('ascii')):self.synced=False;raise StreamError('Escrita serial parcial.')
        self.log('>> '+raw.rstrip())
    def lines(self):
        self.check()
        ls=self.port.ler_linhas()
        for l in ls:
            self.log('<< '+str(l))
            t=temp(l)
            if t:self.last_temp=t;self.last_temp_at=self.clock();self.update({'telemetria':t,'telemetria_at_monotonic':self.last_temp_at})
        return [str(x).strip() for x in ls]
    def clean(self):
        # Late ACK, resend, or reset means boundary lost; don't replay.
        for l in self.lines():
            if _RX_ACK.match(l) or _RX_RESEND.match(l) or _RX_FAULT.match(l):self.synced=False;raise StreamError('Resposta atrasada/reset; sincronização perdida.')
    def reset(self):
        self.clean();self.pending=True;self.wire('M110 N0\n');end=self.clock()+min(self.ack_timeout,10)
        while self.clock()<end:
            ls=self.lines()
            if any(_RX_FAULT.match(l) or _RX_RESEND.match(l) for l in ls):break
            a=[l for l in ls if _RX_ACK.match(l) and not temp(l)]
            if len(a)==1 and not (_RX_N.search(a[0]) and int(_RX_N.search(a[0])[1])!=0):
                self.pending=False;self.last_ack=self.clock();return
            if len(a)>1:break
            self.sleep(.02)
        self.synced=False;raise StreamError('M110 não confirmado; não iniciar.')
    def send(self,cmd,timeout=None):
        self.clean();seq=self.n;raw=packet(seq,cmd);self.pending=True
        end=self.clock()+(timeout if timeout is not None else self.ack_timeout);retries=0;require_number=False;protocol_issue=False;query_temp=None
        self.wire(raw)
        while self.clock()<end:
            self.check()
            # Normal cancel waits only at the current ACK boundary; after 5 s treat as uncertain.
            if self.cancel.is_set():end=min(end,self.clock()+5) if not hasattr(self,'_cancel_deadline') else min(end,self._cancel_deadline);self._cancel_deadline=end
            ls=self.lines();resends=[];acks=[];faults=[]
            for l in ls:
                rr=_RX_RESEND.match(l)
                if rr:resends.append(int(rr[1]));continue
                if _RX_PROTOCOL.match(l):protocol_issue=True;continue
                if _RX_FAULT.match(l):faults.append(l);continue
                if cmd.split()[0].upper()=='M105' and temp(l) and not _RX_ACK.match(l):query_temp=temp(l)
                if _RX_ACK.match(l):
                    if cmd.split()[0].upper()=='M105':
                        t=temp(l) or (query_temp if _RX_N.search(l) else None)
                        if t:acks.append((l,t))
                    elif not temp(l):acks.append((l,None))
            if faults:break
            if resends:
                # Marlin may emit a trailing bare ok with Resend. It is not ACK.
                if len(resends)!=1 or resends[0]!=seq or retries>=2 or not self.last_advanced:
                    self.synced=False;raise StreamError('Resend fora da linha corrente ou sem ACK numerado comprovado; abortado sem replay.')
                retries+=1;self.update({'resends':retries,'resend_line':seq});require_number=True;protocol_issue=False;self.wire(raw);continue
            if protocol_issue and acks:break
            if acks:
                if len(acks)!=1:break
                l,t=acks[0];m=_RX_N.search(l)
                if (m and int(m[1])!=seq) or (require_number and not m):break
                self.last_advanced=bool(m);self.n+=1;self.pending=False;self.last_ack=self.clock();self.update({'ack_serial':seq,'ultimo_ack_monotonic':self.last_ack})
                return t
            self.sleep(.02)
        self.synced=False;raise StreamError(f'ACK ausente/incerto para N{seq} {cmd.split()[0]}; não repetir automaticamente.')
    def cancel_requested(self):
        if self.cancel.is_set():raise InterruptedError('Cancelamento solicitado.')
    def wait_temp(self,axis,target,both=False):
        self.update({'fase_usb':'aquecendo','aguardando':axis,'alvo_espera':target})
        end=self.clock()+self.thermal_timeout;stable=0
        while self.clock()<end:
            self.cancel_requested();t=self.send('M105',min(10,max(.1,end-self.clock())))
            a=t[axis];ok=abs(a['target']-target)<=1 and a['actual']>=target-2 and (not both or a['actual']<=target+2)
            stable=stable+1 if ok else 0;self.update({'amostras_termicas':stable})
            if stable>=3:self.update({'fase_usb':'enviando','aguardando':None});return
            self.sleep(1)
        raise StreamError('Prazo térmico excedido; sem iniciar a próxima linha.')
    def hold(self):
        if not self.pause.is_set():return
        self.send('M400',120);self.update({'fase_usb':'pausado','pausa_confirmada':True})
        end=self.clock()+self.pause_timeout
        while self.pause.is_set():
            self.cancel_requested()
            if self.clock()>=end:raise StreamError('Pausa excedeu prazo; desligamento térmico solicitado.')
            self.send('M105',10);self.sleep(1)
        self.update({'fase_usb':'enviando','pausa_confirmada':False})
    def halt(self):
        # Emergency best-effort. Cannot establish a thermal confirmation after stream ambiguity.
        self.synced=False
        if not self.stopped and self.still_owned():
            self.stopped=True
            try:
                n=self.port.escrever('M112\n')
                self.log('>> M112 (emergência; confirmação física não disponível)')
                self.update({'emergencia_enviada':n==5})
            except Exception as e:self.update({'emergencia_enviada':False,'erro_emergencia':str(e)})
        self.update({'cancelamento_termico':{'confirmado':False,'detalhe':'Fluxo incerto. M112 tentado somente na mesma porta; confirme parada e desligue aquecimento no painel físico.'}})
    def shutdown(self):
        # A stop must not re-trigger cancel deadline for shutdown commands.
        self.cancel.clear()
        if hasattr(self,'_cancel_deadline'):del self._cancel_deadline
        if not self.synced or self.pending:self.halt();return
        try:
            for c in ('M104 S0','M140 S0','M107'):self.send(c,10)
            self.send('M400',120);t=self.send('M105',10)
            ok=t['nozzle']['target']==0 and t['bed']['target']==0
            self.thermal_confirmed=ok
            self.update({'cancelamento_termico':{'confirmado':ok,'detalhe':'Alvos reportados zero; equipamento pode estar quente.' if ok else 'Alvos não zerados. Confira painel físico.'}})
            if not ok:self.halt()
        except Exception:self.synced=False;self.halt()
    def run(self,entries):
        done=0;state='erro'
        try:
            self.update({'fase_usb':'sincronizando','progresso_confirmado':0,'resends':0})
            self.reset()
            for e in entries:
                self.cancel_requested();self.hold();self.cancel_requested()
                cmd=e.cmd.split()[0].upper()
                if cmd in ('M109','M190'):
                    a=GP.parse_parameters(cmd,e.cmd[len(cmd):].upper());target=a.get('S',a.get('R'))
                    self.send(('M104' if cmd=='M109' else 'M140')+' S'+str(target))
                    if cmd=='M109':self.expected_nozzle=target
                    else:self.expected_bed=target
                    self.wait_temp('nozzle' if cmd=='M109' else 'bed',target,'R'in a)
                else:
                    if self.last_temp_at is None or self.clock()-self.last_temp_at>=10:
                        t=self.send('M105',10)
                        for axis,expected in (('nozzle',self.expected_nozzle),('bed',self.expected_bed)):
                            if expected is not None and abs(t[axis]['target']-expected)>1:raise StreamError('Alvo térmico alterado durante o envio.')
                        if self.expected_nozzle is not None and self.expected_nozzle>=170 and t['nozzle']['actual']<self.expected_nozzle-15:raise StreamError('Bico abaixo do limite térmico durante envio.')
                    self.send(e.cmd,120 if cmd in ('G28','M400','G4') else self.ack_timeout)
                    if cmd in ('M104','M140'):
                        target=GP.parse_parameters(cmd,e.cmd[len(cmd):].upper()).get('S')
                        if cmd=='M104':self.expected_nozzle=target
                        else:self.expected_bed=target
                done+=1;self.update({'fase_usb':'enviando','linha':done,'linha_fonte':e.source,'camada':e.layer,'progresso_confirmado':done})
            self.cancel_requested()
            self.shutdown()
            if not self.thermal_confirmed:raise StreamError('Alvos térmicos não confirmados no encerramento.')
            state='controlador_concluiu'
        except InterruptedError as e:
            self.update({'erro_envio':str(e)});self.shutdown();state='cancelado' if self.thermal_confirmed else 'parada_nao_confirmada'
        except Exception as e:
            self.update({'erro_envio':str(e)});self.shutdown();state='erro' if self.thermal_confirmed else 'parada_nao_confirmada'
        finally:self.update({'fase_usb':state,'imprimindo':False,'pausado':False,'pausa_confirmada':False,'linha':done,'qualidade_fisica':'nao_avaliada','stream_sincronizado':self.synced and not self.pending})

class Owner:
    """Explicit process-local selection. No check, launch or call to OctoPrint."""
    def __init__(self,dados,con,other_busy=lambda:False):
        from pathlib import Path
        self.con=con;self.other_busy=other_busy;self.selected=False;self.root=Path(dados)/'usb-direto-r9';self.root.mkdir(parents=True,exist_ok=True)
        self.file=self.root/'estado.json'
        import json
        self.data=json.loads(self.file.read_text('utf8')) if self.file.exists() else {'calibration':{},'quality_history':[]}
        if not isinstance(self.data.get('calibration'),dict) or not isinstance(self.data.get('quality_history'),list):raise ValueError('Estado USB direto inválido.')
    def save(self):
        import json,os,uuid
        tmp=self.root/(uuid.uuid4().hex+'.tmp');tmp.write_text(json.dumps(self.data,ensure_ascii=False,indent=2),encoding='utf8');os.replace(tmp,self.file)
    def select(self,d):
        if d.get('confirmado') is not True or type(d.get('ativo'))!=bool:raise ValueError('Confirme a escolha do proprietário.')
        s=self.con.situacao()
        if s.get('conectado') or s.get('imprimindo') or (self.con.trab and self.con.trab.is_alive()) or self.other_busy():raise ValueError('Aguarde o término e libere a conexão anterior primeiro.')
        if d['ativo'] and d.get('octoprint_liberado') is not True:raise ValueError('Confirme que o outro controlador está desconectado e não reconectará. USB será aberta exclusivamente pelo sistema.')
        self.selected=d['ativo'];return self.status()
    def status(self):
        return {'ativo':self.selected,'estado':self.con.situacao(),'calibration':self.data['calibration'],'quality_history':self.data['quality_history'][-30:],'aviso':'USB exclusivo selecionado; não depende de API OctoPrint. A abertura física é uma ação separada.' if self.selected else 'Selecione USB direto após liberar o outro controlador.'}
    def stop_status(self):
        s=self.con.situacao();active=s.get('imprimindo') and s.get('conectado')
        if active:
            phase=s.get('fase_usb','');stopping=phase in ('cancelamento_solicitado','emergencia_solicitada')
            return {'state':'stopping' if stopping else 'active','target':'usb','message':'Cancelamento solicitado; aguardando ACK e alvos zero.' if stopping else 'Impressão USB direta ativa.','usb':'active','octoprint':'não consultado','thermal':'unknown'}
        th=s.get('cancelamento_termico',{}).get('confirmado')
        return {'state':'idle','target':None,'message':'Sem trabalho ativo; '+('alvos térmicos reportados zero.' if th else 'estado térmico não certificado.'),'usb':'idle','octoprint':'não consultado','thermal':'targets_zero' if th else 'unknown'}
    def stop(self,d):
        s=self.stop_status()
        if d.get('target')!='usb' or s['state']!='active':return {**s,'ok':False,'confirmed':False,'message':'Estado mudou; nenhum cancelamento enviado.'}
        self.con.cancelar()
        return {**self.stop_status(),'ok':True,'confirmed':False,'message':'Cancelamento USB solicitado; confirmação somente após fim do envio e alvos térmicos zerados.'}
    def calibration(self,d):
        from printer_setup import reported_xyz
        import serial_win as SW
        if not self.selected or not self.con.porta or self.con.estado.get('imprimindo') or self.con._native_active:raise ValueError('Conecte USB direto ociosa.')
        if not all(d.get(k) is True for k in ('confirmado','calibre_conhecido','bico_frio','superficie_integra','homing_confirmado')):raise ValueError('Confirme calibre conhecido, bico frio, superfície íntegra e homing/zero lógico nesta superfície.')
        profile=d.get('perfil','');thick=d.get('espessura');surface=d.get('superficie')
        if surface not in ('vidro','pei','superficie_propria'):raise ValueError('Identifique a superfície íntegra atual.')
        if not isinstance(profile,str) or not 1<=len(profile)<=100 or re.search(r'[\x00-\x1f]',profile) or type(thick) not in (int,float) or not math.isfinite(thick) or not .02<=thick<=1:raise ValueError('Perfil ou espessura inválidos.')
        pin=self.con.porta;rows=self.con.comando('M105',3,expected_port=pin)
        ts=[temp(l) for l in rows if _RX_ACK.match(l) and temp(l)]
        if not SW.valid_ack(rows) or len(ts)!=1 or any(x['target']!=0 or x['actual']>40 for x in ts[0].values()):raise ValueError('Aguarde bico/mesa frios e alvos desligados.')
        rows=self.con.comando('M114',4,expected_port=pin)
        if not SW.valid_ack(rows):raise ValueError('M114 não confirmado.')
        xyz=reported_xyz(rows);ref=round(xyz[2]-thick,4)
        if not all(math.isfinite(x) and 0<=x<=1000 for x in xyz) or xyz[2]>10 or abs(ref)>3:raise ValueError('Leitura lógica fora da faixa; revise nivelamento.')
        rec={'perfil':profile,'reported_xyz_mm':xyz,'espessura_mm':thick,'superficie':surface,'homing_confirmado_operador':True,'referencia_logica_mm':ref,'at':time.time(),'scope':'Posição lógica M114 após homing confirmado pelo operador nesta superfície, com calibre informado. Não é sensor absoluto; não altera firmware.'}
        self.data['calibration'][profile]=rec;self.save();return rec
    def feedback(self,d):
        s=self.con.situacao()
        if not self.selected or s.get('imprimindo') or not s.get('sha256_usb') or d.get('resultado') not in ('aprovada','reprovada','inconclusiva'):raise ValueError('Avalie somente tentativa USB encerrada.')
        note=d.get('nota','')
        if not isinstance(note,str) or len(note)>1000:raise ValueError('Nota inválida.')
        r={'sha256':s['sha256_usb'],'arquivo':s.get('arquivo'),'fase_controlador':s.get('fase_usb'),'resultado':d['resultado'],'nota':note,'at':time.time()}
        self.data['quality_history'].append(r);self.data['quality_history']=self.data['quality_history'][-200:];self.con.estado['qualidade_fisica']=d['resultado'];self.save();return r

