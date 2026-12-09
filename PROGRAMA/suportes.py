"""Planar support footprint planning, preview only. No physical print guarantees."""
import math
from shapely.geometry import GeometryCollection, box
from shapely.ops import unary_union
from shapely.affinity import translate


def polys(g):
    if g.is_empty: return
    if g.geom_type == 'Polygon': yield g
    elif hasattr(g, 'geoms'):
        for p in g.geoms: yield from polys(p)


def union(gs):
    return unary_union([p for g in gs for p in polys(g)])


def taper(g, step, width):
    """Top-down taper with bounded inward drift toward nearest neighboring branch.
    Preserve a minimum printable-size footprint where possible. Not a tree optimizer.
    """
    parts=list(polys(g))
    if len(parts)>512: raise ValueError('Excesso de ramos de suporte.')
    centers=[p.centroid for p in parts]; out=[]
    for i,p in enumerate(parts):
        q=p.buffer(-step/2)
        if q.is_empty or q.buffer(-width).is_empty: q=p
        # Shift by <= step/2; retain positive overlap with parent.
        if len(parts)>1 and step>0:
            c=centers[i]; j=min((j for j in range(len(parts)) if j!=i),key=lambda j:c.distance(centers[j]))
            d=c.distance(centers[j]); t=min(step/2,d/2)
            if d>1e-9 and p.distance(parts[j])<=max(4*width,8*step):
                s=translate(q,xoff=(centers[j].x-c.x)*t/d,yoff=(centers[j].y-c.y)*t/d)
                if s.intersection(p).area>1e-8:q=s
        out.append(q)
    return union(out)


def plan(sections,h,width,bed,*,mode='normal',angle=45,xy=.3,z=.2,branch_angle=25,interface=2):
    if mode not in ('normal','ramificado'): raise ValueError('Tipo de suporte inválido.')
    for name,val,lo,hi in [('h',h,.05,1),('width',width,.15,2),('angle',angle,5,90),('xy',xy,0,5),('z',z,0,5),('branch_angle',branch_angle,0,45),('interface',interface,0,10)]:
        if not math.isfinite(val) or not lo<=val<=hi:raise ValueError('Parâmetro inválido de suporte: '+name)
    if int(interface)!=interface:raise ValueError('Interface deve ser inteira.')
    interface=int(interface)
    n=len(sections); empty=GeometryCollection(); seeds=[empty]*n; raw=[empty]*n; skins=[empty]*n; demands=[]
    # Angle from horizontal: greater angle => less allowed lateral overhang.
    reach=h/math.tan(math.radians(angle)); gap=math.ceil(z/h-1e-9)
    domain=box(0,0,bed[0],bed[1]); step=h*math.tan(math.radians(branch_angle))
    for k in range(1,n):
        below=sections[k-1]; cover=below.buffer(reach) if not below.is_empty else empty
        need=union([sections[k].difference(cover)])
        if need.area<=1e-8:continue
        j=k-1-gap; demands.append((k,j,need))
        if j>=0:seeds[j]=union([seeds[j],need])
    carry=empty
    for j in range(n-1,-1,-1):
        if mode=='ramificado' and not carry.is_empty:carry=taper(carry,step,width)
        # Clearance from all model slices through the vertical gap, not contact layer.
        blocked=union(sections[max(0,j-gap):min(n,j+gap+1)])
        if not blocked.is_empty and xy:blocked=blocked.buffer(xy)
        raw[j]=union([carry,seeds[j]]).intersection(domain).difference(blocked)
        raw[j]=union([raw[j]])
        carry=raw[j]
    # Keep components with area overlap to previous support layer, connected to bed.
    connected=[empty]*n
    for j,g in enumerate(raw):
        connected[j]=g if j==0 else union([p for p in polys(g) if p.intersection(connected[j-1]).area>1e-8])
    for j,g in enumerate(connected):
        if interface:skins[j]=g.intersection(union(seeds[j:min(n,j+interface)]))
    missing=sum(need.area if j<0 else need.difference(connected[j]).area for k,j,need in demands)
    total=sum(need.area for k,j,need in demands)
    return connected,skins,dict(balancos=len(demands),area_balanco_mm2=round(total,4),area_sem_cobertura_mm2=round(missing,4),camadas_suporte=sum(not g.is_empty for g in connected),volume_envelope_mm3=round(sum(g.area*h for g in connected),4),folga_z_camadas=gap)
