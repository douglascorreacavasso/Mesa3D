"""Regional infill, repeatable hand-drawn tiles and geometric orientation analysis.
All coordinates are printer XYZ in mm except normalized tile points. Preview only.
"""
import math
from shapely.geometry import box, LineString, GeometryCollection, Point, Polygon
from shapely.affinity import rotate, translate, scale
from shapely.ops import unary_union
from preenchimentos import PATTERNS, paths, lines
REGIONAL_PATTERNS=PATTERNS+("direcional",)

def number(v,lo,hi):
    if isinstance(v,bool):raise ValueError('Número inválido.')
    v=float(v)
    if not math.isfinite(v) or not lo<=v<=hi:raise ValueError('Número fora dos limites.')
    return v

def validate(a,mesa,default,density):
    raw=a.get('padroes_personalizados',[]); rs=a.get('regioes_infill',[])
    if not isinstance(raw,list) or len(raw)>24 or not isinstance(rs,list) or len(rs)>32:raise ValueError('Limite de padrões/regiões.')
    tiles={}
    for t in raw:
        if not isinstance(t,dict) or 'id' not in t or 'tracos' not in t:raise ValueError('Padrão inválido.')
        key=t['id']; strokes=t['tracos']
        if not isinstance(key,str) or not key.startswith('custom:') or len(key)>80 or key in tiles:raise ValueError('ID de padrão inválido.')
        if not isinstance(strokes,list) or not 1<=len(strokes)<=100:raise ValueError('Desenhe um padrão válido.')
        if any(not isinstance(p,list) for p in strokes):raise ValueError('Traços inválidos.')
        if sum(len(p) for p in strokes)>3000:raise ValueError('Limite de pontos por padrão.')
        seg=[]
        for p in strokes:
            if len(p)<2 or any(not isinstance(v,list) or len(v)!=2 for v in p):raise ValueError('Traço inválido.')
            ln=LineString([(number(x,0,1),number(y,0,1)) for x,y in p]);
            if ln.length>1e-7:seg.append(ln)
        if not seg:raise ValueError('Padrão vazio.')
        tiles[key]=(unary_union(seg),number(t.get('passo',10),.5,200))
    def pat(p):
        if not isinstance(p,str) or (p not in REGIONAL_PATTERNS and p not in tiles):raise ValueError('Padrão desconhecido: '+str(p))
        return p
    base=(pat(default),density,number(a.get('angulo_infill',0),-360,360))
    out=[]
    for i,r in enumerate(rs):
        if not isinstance(r,dict) or not isinstance(r.get('limites'),list):raise ValueError('Região inválida.')
        b=r['limites'];
        if len(b)!=6:raise ValueError('Região exige X,Y,Z mínimos e máximos.')
        b=[number(v,0,mesa[j%3]) for j,v in enumerate(b)]
        if any(b[j]>=b[j+3] for j in range(3)):raise ValueError('Região sem volume.')
        shape=r.get('forma','retangulo')
        if shape=='retangulo': xy=box(b[0],b[1],b[3],b[4])
        elif shape=='elipse': xy=scale(Point((b[0]+b[3])/2,(b[1]+b[4])/2).buffer(1, resolution=32),(b[3]-b[0])/2,(b[4]-b[1])/2)
        elif shape=='poligono':
            pts=r.get('pontos')
            if not isinstance(pts,list) or not 3<=len(pts)<=128 or any(not isinstance(p,list) or len(p)!=2 for p in pts):raise ValueError('Polígono precisa de 3 a 128 pontos XY.')
            pts=[(number(x,b[0],b[3]),number(y,b[1],b[4])) for x,y in pts]
            xy=Polygon(pts)
            if not xy.is_valid or xy.area<=1e-9:raise ValueError('Polígono inválido ou cruzado.')
        else:raise ValueError('Forma de região desconhecida.')
        out.append((i+1,xy,b[2],b[5],(pat(r.get('padrao',default)),number(r.get('densidade',density),0,100),number(r.get('angulo',0),-360,360))))
    return tiles,out,base,number(a.get('direcao_carga',0),-360,360)

def partition(g,z,regions,base):
    # Later entries override earlier entries; no area is assigned twice.
    rest=g
    for idx,xy,z0,z1,settings in reversed(regions):
        if z0<=z<z1:
            hit=rest.intersection(xy)
            if hit.area>1e-9:yield idx,hit,settings
            rest=rest.difference(xy)
    if rest.area>1e-9:yield 0,rest,base

def tile_paths(g,tile,w,density):
    geom,pitch=tile
    # nominal density sets pitch based on normalized unique line length; pitch is reference at 20%.
    pitch=pitch*20/density
    if pitch<max(.15,w):raise ValueError('Padrão personalizado denso demais: aumente o passo ou reduza densidade.')
    x0,y0,x1,y1=g.bounds
    a,b=math.floor(x0/pitch),math.floor(x1/pitch);c,d=math.floor(y0/pitch),math.floor(y1/pitch)
    if (b-a+1)*(d-c+1)*max(1,len(list(lines(geom))))>100000:raise ValueError('Limite de repetição do desenho.')
    unit=scale(geom,pitch,pitch,origin=(0,0))
    collection=unary_union([translate(unit,i*pitch,j*pitch) for i in range(a,b+1) for j in range(c,d+1)])
    return list(lines(g.intersection(collection)))

def generate(g,settings,tiles,w,z,k,seed,raster,inset,rings):
    pat,den,angle=settings
    if den==0 or g.is_empty:return []
    local=rotate(g,-angle,origin=(0,0)) if angle else g
    if pat in tiles and den<100:ps=tile_paths(local,tiles[pat],w,den)
    elif pat=='direcional' and den<100:ps=list(raster(local,w*100/den,False))
    else:ps=paths(local,w,den,'linhas' if den==100 else pat,z,k,seed,raster,inset,rings)
    # rotate back and intersect again for numerical boundary safety
    if angle:ps=[q for p in ps for q in lines(g.intersection(rotate(LineString(p),angle,origin=(0,0))))]
    return ps

class Metrics:
    def __init__(self,angle):self.x=math.cos(math.radians(angle));self.y=math.sin(math.radians(angle));self.total=0.;self.aligned=0.;self.xx=0.;self.xy=0.;self.yy=0.
    def add(self,ps):
        for p in ps:
            for a,b in zip(p,p[1:]):
                dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy)
                if l<=1e-9:continue
                x,y=dx/l,dy/l;self.total+=l;self.aligned+=l*(x*self.x+y*self.y)**2;self.xx+=l*x*x;self.xy+=l*x*y;self.yy+=l*y*y
    def report(self):
        t=self.total
        return dict(comprimento_mm=t,alinhamento=self.aligned/t if t else None,tensor_xy=[[self.xx/t,self.xy/t],[self.xy/t,self.yy/t]] if t else None)
