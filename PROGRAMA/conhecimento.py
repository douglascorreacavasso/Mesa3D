"""Local evidence ledger and deterministic, advisory-only diagnosis; no machine commands."""
import sqlite3, json, hashlib, uuid, datetime, pathlib, contextlib, re
from uso_do_grafo import UsoDoGrafo
SCHEMA='mesa3d.knowledge.v1'
RULES={
 'aderencia':('Primeira camada não adere','https://help.prusa3d.com/article/first-layer-issues_1804', [('mesa_suja','Superfície contaminada',['superficie_suja'],'Verifique o procedimento de limpeza recomendado pelo fabricante.'),('z_offset','Distância inicial incorreta',['linha_solteira','linha_esmagada'],'Compare a primeira camada com o padrão de calibração do fabricante.'),('mesa_irregular','Superfície irregular',['altura_variavel'],'Compare o mapa da bancada e a calibração.')]),
 'subextrusao':('Subextrusão','https://help.prusa3d.com/article/under-extrusion_2007',[('alimentacao','Alimentação irregular',['filamento_preso','extrusor_estala'],'Inspecione o caminho do filamento e a alimentação conforme o manual.'),('bico','Obstrução ou perfil inadequado',['fluxo_irregular'],'Confira o bico, material e perfil compatíveis; não force o extrusor.')]),
 'deslocamento':('Deslocamento de camadas','https://help.prusa3d.com/article/layer-shifting_2020',[('obstrucao','Interferência mecânica',['obstaculo','cabo_preso'],'Com a máquina parada, confira interferências e cabos.'),('correia','Transmissão ou fixação',['correia_frouxa'],'Inspecione correias e polias segundo o fabricante.')]),
 'fios':('Fios entre peças','https://help.prusa3d.com/article/stringing-and-oozing_1805',[('retracao','Perfil de retração inadequado',['fios_deslocamento'],'Compare os parâmetros com o perfil homologado do material.')]),
 'delaminacao':('Separação de camadas','https://help.prusa3d.com/article/layer-separation-and-splitting-fdm_1806',[('adesao_camadas','Condições de deposição incompatíveis',['rachadura_horizontal'],'Compare material, ambiente e perfil do fabricante.')])}
EVIDENCE=sorted({e for _,_,rules in RULES.values() for _,_,es,_ in rules for e in es})
RESULTS={'nao_testado','melhorou','sem_mudanca','piorou'}
def field(d,key,limit=200,required=False):
    v=d.get(key,'')
    if not isinstance(v,str) or len(v)>limit or (required and not v.strip()):raise ValueError('Campo inválido: '+key)
    return v.strip()
def key(kind,label):return kind+':'+hashlib.sha256(label.casefold().encode()).hexdigest()[:32]
class Knowledge:
    def __init__(self,root):
        self.path=pathlib.Path(root)/'conhecimento.sqlite';self.path.parent.mkdir(parents=True,exist_ok=True)
        self.uso=UsoDoGrafo(self.path.with_name('grafo-aprendizado.sqlite'),'Mesa3D')
        with self.db() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL, created TEXT NOT NULL); CREATE TABLE IF NOT EXISTS nodes(id TEXT PRIMARY KEY, label TEXT NOT NULL, kind TEXT NOT NULL, count INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS edges(src TEXT NOT NULL REFERENCES nodes(id), dst TEXT NOT NULL REFERENCES nodes(id), relation TEXT NOT NULL, count INTEGER NOT NULL, PRIMARY KEY(src,dst,relation));''')
    @contextlib.contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=10);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON')
        try:
            with c:yield c
        finally:c.close()
    def _node(self,c,kind,label):
        i=key(kind,label);c.execute('INSERT INTO nodes VALUES(?,?,?,1) ON CONFLICT(id) DO UPDATE SET count=count+1',(i,label,kind));return i
    def _edge(self,c,src,dst,rel):
        c.execute('INSERT INTO edges VALUES(?,?,?,1) ON CONFLICT(src,dst,relation) DO UPDATE SET count=count+1',(src,dst,rel))
    def _event(self,c,kind,data):
        i=str(uuid.uuid4());c.execute('INSERT INTO events VALUES(?,?,?,?)',(i,kind,json.dumps(data,ensure_ascii=False,allow_nan=False),datetime.datetime.now(datetime.timezone.utc).isoformat()));return i
    def observe(self,kind,text,nos=()):
        if not isinstance(kind,str) or not isinstance(text,str):return
        data={'operacao':kind[:100],'observacao':text[:4000],'origem':'registro_operacional','resultado':'não verificado'}
        with self.db() as c:
            i=self._event(c,'operacao',data);op=self._node(c,'operacao',data['operacao']);ep=self._node(c,'episodio',i);self._edge(c,ep,op,'registra')
            for n in list(nos)[:32]:
                if isinstance(n,(tuple,list)) and len(n)==4 and all(isinstance(v,str) for v in n):self._edge(c,ep,self._node(c,'entidade',n[1][:200]),'menciona')
        return i
    def catalog(self,d=None):return {'symptoms':[{'id':k,'nome':v[0],'evidencias':sorted({e for _,_,es,_ in v[2] for e in es})} for k,v in RULES.items()]}
    def diagnose(self,d):
        if not isinstance(d,dict):raise ValueError('Objeto esperado')
        symptom=field(d,'sintoma',50,True); evidence=d.get('evidencias',[])
        if symptom not in RULES or not isinstance(evidence,list) or len(evidence)>30 or any(not isinstance(e,str) or e not in EVIDENCE for e in evidence):raise ValueError('Sintoma ou evidência inválida.')
        name,source,rules=RULES[symptom];matched=set(evidence)
        with self.db() as c:
            history=[json.loads(r[0]) for r in c.execute("SELECT payload FROM events WHERE kind='caso' ORDER BY rowid DESC LIMIT 2000")]
        printer=field(d,'impressora'); material=field(d,'material')
        rows=[]
        for ident,label,ev,action in rules:
            subset=[h for h in history if h['sintoma']==symptom and h['hipotese']==ident and printer and material and h['impressora'].casefold()==printer.casefold() and h['material'].casefold()==material.casefold()]
            rows.append({'id':ident,'hipotese':label,'evidencias_compativeis':sorted(matched.intersection(ev)),'pontuacao':len(matched.intersection(ev)),'verificacao':action,'fonte':source,'historico':{r:sum(h['resultado']==r for h in subset) for r in sorted(RESULTS)}})
        return {'sintoma':name,'hipoteses':sorted(rows,key=lambda r:-r['pontuacao']),'aviso':'Hipóteses, não diagnóstico confirmado. Pontuação é quantidade de evidências coincidentes, não probabilidade. Nenhuma configuração é alterada.'}
    def record(self,d):
        result=self.diagnose(d); symptom=d['sintoma']; hyp=field(d,'hipotese',50,True);out=field(d,'resultado',30,True)
        if hyp not in {x['id'] for x in result['hipoteses']} or out not in RESULTS:raise ValueError('Hipótese ou resultado inválido.')
        data={k:field(d,k,2000 if k in ('observacao','correcao','evidencia','esperado','observado') else 200,k in ('impressora','material','observacao')) for k in ('impressora','material','observacao','correcao','evidencia','esperado','observado','perfil')}
        if out!='nao_testado' and (not data['correcao'] or not data['observado']):raise ValueError('Descreva a correção e o resultado observado.')
        data.update(sintoma=symptom,hipotese=hyp,resultado=out,evidencias=sorted(set(d.get('evidencias',[]))),origem='relato_usuario',confianca='autodeclarado',fonte=RULES[symptom][1])
        with self.db() as c:
            i=self._event(c,'caso',data);ep=self._node(c,'episodio',i)
            for typ,label,rel in [('impressora',data['impressora'],'usa_impressora'),('material',data['material'],'usa_material'),('sintoma',symptom,'relata_sintoma'),('hipotese',hyp,'avalia_hipotese'),('resultado',out,'relata_resultado')]:self._edge(c,ep,self._node(c,typ,label),rel)
            if data['correcao']:self._edge(c,ep,self._node(c,'correcao',data['correcao']),'relata_correcao')
        # Grafo de aprendizado: só conta o que foi testado; melhorou = acerto, sem mudança ou piorou = erro.
        if out!='nao_testado':self.uso.passo('correcao:'+hyp,out=='melhorou',origem='sintoma:'+symptom,destino=out,evento_id=i)
        return {'ok':True,'id':i}
    def importar_caso_fdm(self,d):
        """Versioned advisory evidence; stable file SHA prevents duplicate graph counts."""
        if not isinstance(d,dict) or d.get("schema")!="mesa3d.fdm-case/1" or not re.fullmatch(r"[a-f0-9]{64}",str(d.get("sha256",""))):raise ValueError("Caso FDM inválido.")
        if d.get("resultado_fisico") not in ("reprovada","aprovada","inconclusiva") or d.get("sintoma") not in RULES or not isinstance(d.get("parametros"),dict):raise ValueError("Evidência FDM inválida.")
        for k in ("origem","controlador","material","observacao","aviso"):
            field(d,k,2000,True)
        data={k:d[k] for k in ("schema","sha256","origem","controlador","resultado_fisico","sintoma","material","observacao","parametros","aviso")}
        if isinstance(d.get("hipotese_proxima"),dict):data["hipotese_proxima"]=d["hipotese_proxima"]
        payload=json.dumps(data,ensure_ascii=False,allow_nan=False)
        if len(payload)>12000:raise ValueError("Caso FDM acima do limite.")
        ident="fdm:"+data["sha256"]
        with self.db() as c:
            cur=c.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?)",(ident,"caso_fdm",payload,datetime.datetime.now(datetime.timezone.utc).isoformat()))
            if cur.rowcount==0:return {"ok":True,"id":ident,"novo":False}
            ep=self._node(c,"episodio",ident)
            for typ,label,rel in (("sintoma",data["sintoma"],"relata_sintoma"),("resultado_fisico",data["resultado_fisico"],"relata_resultado_fisico"),("controlador",data["controlador"],"relata_controlador"),("material",data["material"],"usa_material")):
                self._edge(c,ep,self._node(c,typ,label),rel)
        # No correction-success scoring: the upcoming hypothesis is not tested.
        return {"ok":True,"id":ident,"novo":True}
    def casos_fdm(self,d=None):
        with self.db() as c:return {"casos":[json.loads(r[0]) for r in c.execute("SELECT payload FROM events WHERE kind='caso_fdm' ORDER BY rowid DESC LIMIT 200")],"aviso":"Relatos físicos, não certificados; não alteram configurações."}
    def suggestions(self,d):
        symptom=field(d,'sintoma',50,True)
        if symptom not in RULES:raise ValueError('Sintoma inválido.')
        names={r[0]:r[1] for r in RULES[symptom][2]}
        return {'sintoma':symptom,'sugestoes':[dict(s,hipotese=names.get(s['acao'][9:],s['acao'])) for s in self.uso.sugerir('sintoma:'+symptom)],'aviso':'Ordem pelo que já deu certo nesta instalação. Não altera a máquina.'}
    def export_mnemos(self,d=None):return {'eventos':self.uso.exportar_mnemos()}
    def summary(self,d=None):
        with self.db() as c:
            return {'schema':SCHEMA,'episodios':c.execute('SELECT count(*) FROM events').fetchone()[0],'nos':c.execute('SELECT count(*) FROM nodes').fetchone()[0],'arestas':c.execute('SELECT count(*) FROM edges').fetchone()[0],'casos':c.execute("SELECT count(*) FROM events WHERE kind='caso'").fetchone()[0]}
    def export(self,d=None):
        with self.db() as c:
            # Bounded export; report truncation explicitly rather than silently losing history.
            total=c.execute('SELECT count(*) FROM events').fetchone()[0]
            events=[{'id':r['id'],'tipo':r['kind'],'data':r['created'],'dados':json.loads(r['payload'])} for r in c.execute('SELECT * FROM events ORDER BY rowid DESC LIMIT 1000')]
            nodes=[dict(r) for r in c.execute('SELECT * FROM nodes ORDER BY count DESC,id LIMIT 10000')]; ids={n['id'] for n in nodes}
            edges=[dict(r) for r in c.execute('SELECT * FROM edges ORDER BY count DESC,src,dst LIMIT 20000') if r['src'] in ids and r['dst'] in ids]
            return {'schema':SCHEMA,'producer':'Mesa3D 3.1B','compatibilidade':'intercambio JSON; não é contrato GEP nativo','episodios':events,'nos':nodes,'arestas':edges,'totais':{'episodios':total,'nos':c.execute('SELECT count(*) FROM nodes').fetchone()[0],'arestas':c.execute('SELECT count(*) FROM edges').fetchone()[0]},'aviso':'Contém relatos locais; revisar antes de compartilhar. Limites: 1000 episódios, 10000 nós, 20000 arestas.'}
    def graph(self):
        with self.db() as c:
            ns=[dict(id=r['id'],texto=r['label'],tipo=r['kind'],camada='conhecimento',massa=r['count'],fonte='local') for r in c.execute('SELECT * FROM nodes ORDER BY count DESC,id LIMIT 260')];ids={n['id'] for n in ns}
            es=[dict(de=r['src'],para=r['dst'],tipo=r['relation'],peso=r['count'],usos=r['count']) for r in c.execute('SELECT * FROM edges ORDER BY count DESC LIMIT 1500') if r['src'] in ids and r['dst'] in ids]
        return {'nos':ns,'arestas':es,'episodios':self.summary()['episodios']}
