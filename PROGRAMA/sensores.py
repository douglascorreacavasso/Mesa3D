"""Read-only telemetry and advisory calibration; no G-code, no firmware writes."""
import math, re, statistics, datetime
from urllib.parse import urlencode, quote
import frota_api as f
SUPPORTED=('Moonraker','OctoPrint','PrusaLink')
MOON_TYPES={'extruder':'temperatura','heater_bed':'temperatura','heater_generic':'temperatura','temperature_sensor':'temperatura','temperature_fan':'temperatura','fan':'ventilador','fan_generic':'ventilador','heater_fan':'ventilador','controller_fan':'ventilador','filament_switch_sensor':'filamento','filament_motion_sensor':'filamento','probe':'sonda','toolhead':'movimento','print_stats':'trabalho','webhooks':'estado'}
NAME=re.compile(r'^[A-Za-z0-9_ .-]{1,100}$')

def number(x):
    return float(x) if type(x) in (int,float) and math.isfinite(x) else None

def obj(x): return x if isinstance(x,dict) else {}
def sensor(name,kind,values):
    return {'nome':name,'tipo':kind,'valores':{k:v for k,v in values.items() if v is not None},'origem':'API do firmware/servidor'}
def thermal(name,d):
    return sensor(name,'temperatura',{'atual_c':number(d.get('temperature',d.get('actual'))),'alvo_c':number(d.get('target'))})
def normalize(proto,data):
    data=obj(data); out=[]; state=None
    if proto=='Moonraker':
        status=obj(obj(data.get('result')).get('status'))
        for name,d in status.items():
            if not isinstance(name,str) or not NAME.fullmatch(name):continue
            kind=MOON_TYPES.get(name.split(' ')[0]);d=obj(d)
            if kind=='temperatura':out.append(thermal(name,d))
            elif kind=='ventilador':out.append(sensor(name,kind,{'fracao':number(d.get('speed')),'rpm':number(d.get('rpm'))}))
            elif kind=='filamento':out.append(sensor(name,kind,{k:d.get(k) for k in ('enabled','filament_detected') if type(d.get(k)) is bool}))
            elif kind=='sonda':out.append(sensor(name,kind,{'acionada':d.get('last_query') if type(d.get('last_query')) is bool else None,'ultimo_z_mm':number(d.get('last_z_result'))}))
            elif kind=='movimento':
                p=d.get('position');out.append(sensor(name,kind,{'posicao_xyz_mm':list(p[:3]) if isinstance(p,list) and len(p)>=3 and all(number(v) is not None for v in p[:3]) else None,'eixos_referenciados':d.get('homed_axes') if isinstance(d.get('homed_axes'),str) else None}))
        state=obj(status.get('print_stats')).get('state') or obj(status.get('webhooks')).get('state')
    elif proto=='OctoPrint':
        for name,d in obj(data.get('temperature')).items():
            if isinstance(name,str) and NAME.fullmatch(name):out.append(thermal(name,obj(d)))
        state=obj(data.get('state')).get('text')
    elif proto=='PrusaLink':
        d=obj(data.get('printer'));state=d.get('state')
        for name in ('nozzle','bed'):
            if 'temp_'+name in d or 'target_'+name in d:out.append(thermal(name,{'actual':d.get('temp_'+name),'target':d.get('target_'+name)}))
        for name in ('fan_hotend','fan_print'):
            if name in d:out.append(sensor(name,'ventilador',{'rpm':number(d[name])}))
        if 'axis_z' in d:out.append(sensor('axis_z','movimento',{'z_mm':number(d['axis_z'])}))
    return {'estado':state if isinstance(state,str) else None,'sensores':out[:64]}

def query(d):
    proto=d.get('proto');key=d.get('key','')
    if proto not in SUPPORTED:raise ValueError('Telemetria normalizada disponível para Moonraker, OctoPrint e PrusaLink')
    if not isinstance(key,str) or len(key)>512 or '\r' in key or '\n' in key:raise ValueError('Chave inválida')
    u=f.validate(d.get('endereco',''));errors=[];inventory=[]
    def read(path):
        try:
            r=f.read(u,path,key)
            if r.get('ok'):return obj(r.get('data'))
            errors.append({'rota':path.split('?')[0],'http':r.get('http'),'erro':'consulta não disponível'})
        except Exception as e:errors.append({'rota':path.split('?')[0],'erro':type(e).__name__})
        return None
    if proto=='Moonraker':
        discovered=read('/printer/objects/list'); names=obj(obj(discovered).get('result')).get('objects',[])
        if isinstance(names,list):inventory=[n for n in names if isinstance(n,str) and NAME.fullmatch(n) and n.split(' ')[0] in MOON_TYPES][:32]
        # Query only explicitly permitted objects, and only known telemetry fields.
        fields={'temperatura':'temperature,target','ventilador':'speed,rpm','filamento':'enabled,filament_detected','sonda':'last_query,last_z_result','movimento':'position,homed_axes','trabalho':'state','estado':'state'}
        selected=inventory or ['extruder','heater_bed','print_stats','webhooks']
        data=read('/printer/objects/query?'+urlencode([(n,fields[MOON_TYPES[n.split(' ')[0]]]) for n in selected]))
        # Some firmware versions reject optional fields. Retry only allowlisted names without field filters.
        if data is None and inventory:data=read('/printer/objects/query?'+'&'.join(quote(n,safe='') for n in inventory))
    else:data=read('/api/printer' if proto=='OctoPrint' else '/api/v1/status')
    normalized=normalize(proto,data);return {'ok':data is not None and bool(normalized['sensores'] or normalized['estado']), 'parcial':bool(errors),'protocolo':proto,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'inventario':inventory,'falhas':errors,**normalized,'somente_leitura':True}

def calibrate(d):
    axis=d.get('eixo');nominal=number(d.get('nominal_mm'));measure=d.get('medidas_mm');steps=number(d.get('passos_atuais'))
    if axis not in ('X','Y','Z','E'):raise ValueError('Eixo inválido')
    if nominal is None or not 0<nominal<=2000 or not isinstance(measure,list) or not 3<=len(measure)<=30 or any(number(x) is None or not 0<x<=4000 for x in measure):raise ValueError('Informe referência positiva e 3 a 30 medições positivas em mm')
    if d.get('passos_atuais') is not None and (steps is None or not 0<steps<=100000):raise ValueError('Passos atuais inválidos')
    mean=statistics.mean(measure);ratio=nominal/mean;sd=statistics.stdev(measure);error=(mean-nominal)/nominal*100
    warnings=['Estimativa dimensional; não altera firmware. Erro de peça pode decorrer de contração, folga, fluxo ou método de medição.']
    if axis=='E':warnings.append('Use comprimento de filamento efetivamente medido, não dimensão da peça.')
    if abs(error)>5:warnings.append('Desvio superior a 5%: investigar causa antes de qualquer ajuste.')
    if sd/mean>0.01:warnings.append('Baixa repetibilidade: repetir medição e verificar instrumento/mecânica.')
    return {'eixo':axis,'nominal_mm':nominal,'n':len(measure),'media_mm':mean,'desvio_amostral_mm':sd,'amplitude_mm':max(measure)-min(measure),'erro_percentual':error,'fator_dimensional':ratio,'passos_hipoteticos':steps*ratio if steps is not None else None,'avisos':warnings,'aplicado':False}
