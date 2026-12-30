"""Advisory values from the exact Prusa CLI export and the confirmed material profile.

No machine commands, no physical measurement, no modification of a G-code file.
Unknown and conflicting estimates remain None, never zero or invented PLA mass.
"""
import math
import re

_LIMIT=20_000_000
_TIME=re.compile(r"^(?:(\d{1,5})d\s*)?(?:(\d{1,5})h\s*)?(?:(\d{1,5})m\s*)?(?:(\d{1,5})s\s*)?$")
_NUM=re.compile(r"^(?:0|[1-9]\d{0,11})(?:\.\d{1,8})?$")
_KEYS={
    "estimated printing time (normal mode)":("tempo_normal_s","time"),
    "estimated printing time (silent mode)":("tempo_silencioso_s","time"),
    "estimated first layer printing time (normal mode)":("tempo_primeira_normal_s","time"),
    "estimated first layer printing time (silent mode)":("tempo_primeira_silencioso_s","time"),
    "filament used [mm]":("filamento_reportado_mm","num"),
    "filament used [cm3]":("volume_reportado_cm3","num"),
    "total filament used [g]":("massa_reportada_g","num"),
    "total filament cost":("custo_reportado","num"),
}

def _value(raw,kind):
    if kind=="time":
        m=_TIME.fullmatch(raw)
        if not m or not any(x is not None for x in m.groups()):return None
        d,h,mn,s=(int(x or 0) for x in m.groups())
        # Real Prusa may report hours without days, but subordinate units are canonical.
        if (d and h>=24) or ((d or h) and mn>=60) or ((d or h or mn) and s>=60):return None
        seconds=d*86400+h*3600+mn*60+s
        return seconds if 0<seconds<=365*86400 else None
    if not _NUM.fullmatch(raw):return None
    value=float(raw)
    return value if math.isfinite(value) and 0<=value<=1e12 else None

def parse_cli_metadata(text):
    if not isinstance(text,str) or len(text)>_LIMIT:raise ValueError("Metadados G-code fora do limite.")
    observed={field:set() for field,_ in _KEYS.values()}
    for line in text.splitlines():
        if not line.startswith(";") or len(line)>256 or "=" not in line:continue
        key,raw=line[1:].split("=",1)
        spec=_KEYS.get(key.strip().lower())
        if spec:
            field,kind=spec
            observed[field].add(_value(raw.strip(),kind))
    return {field:next(iter(values)) if len(values)==1 else None for field,values in observed.items()}

def metadata_summary(text,extrusion_mm,diameter_mm,density_g_cm3=0,cost_per_kg=0):
    for name,v,lo,hi in [
        ("extrusão",extrusion_mm,0,1e12),("diâmetro",diameter_mm,1,3),
        ("densidade",density_g_cm3,0,25),("custo",cost_per_kg,0,1e6)]:
        if type(v) not in (float,int) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError("Metadado inválido: "+name)
    out=parse_cli_metadata(text)
    volume=extrusion_mm*math.pi*(diameter_mm/2)**2/1000
    mass=volume*density_g_cm3 if density_g_cm3>0 else None
    cost=mass*cost_per_kg/1000 if mass is not None and cost_per_kg>0 else None
    # Prusa reports a zero mass/cost when the profile does not provide those inputs.
    if not density_g_cm3:out["massa_reportada_g"]=None
    if not density_g_cm3 or not cost_per_kg:out["custo_reportado"]=None
    return dict(out,origem="prusa_cli_comentarios",medicao_fisica=False,
                filamento_analisado_mm=extrusion_mm,volume_calculado_cm3=round(volume,6),
                densidade_perfil_g_cm3=density_g_cm3 or None,
                massa_calculada_g=round(mass,3) if mass is not None else None,
                custo_calculado=round(cost,4) if cost is not None else None)
