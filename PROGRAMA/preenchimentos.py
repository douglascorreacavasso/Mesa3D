"""Original experimental sparse infill generators. All paths are clipped to the core.
Density is a nominal length/area target, not a guaranteed occupied volume.
"""
import math, random
from shapely.geometry import LineString, MultiLineString, MultiPoint, box
from shapely.ops import linemerge, voronoi_diagram, unary_union
from shapely.affinity import rotate

PATTERNS=('linhas','grade','triangulos','giroide','colmeia','voronoi','concentrico')
MAX_GRID=120000

def lines(g):
    if g.geom_type=='LineString' and g.length>1e-6:yield list(g.coords)
    elif hasattr(g,'geoms'):
        for child in g.geoms:yield from lines(child)

def clipped(g,segments):
    # A single collection intersection prevents extrusion through holes; merge shared endpoints.
    if not segments:return []
    geom=g.intersection(MultiLineString(segments))
    if geom.geom_type=='MultiLineString':geom=linemerge(geom)
    return list(lines(geom))

def lattice_bounds(g,pitch,margin=2):
    x0,y0,x1,y1=g.bounds
    a,b=math.floor(x0/pitch)-margin,math.ceil(x1/pitch)+margin
    c,d=math.floor(y0/pitch)-margin,math.ceil(y1/pitch)+margin
    if (b-a+1)*(d-c+1)>MAX_GRID:raise ValueError('Preenchimento: limite de complexidade da malha.')
    return a,b,c,d

def honeycomb(g,w,f):
    # Each flat-top regular hexagon contributes 3 unique edges, area 3sqrt(3)s²/2.
    s=2*w/(math.sqrt(3)*f)
    x0,y0,x1,y1=g.bounds
    a,b=math.floor(x0/(1.5*s))-2,math.ceil(x1/(1.5*s))+2
    c,d=math.floor(y0/(math.sqrt(3)*s))-2,math.ceil(y1/(math.sqrt(3)*s))+2
    if (b-a+1)*(d-c+1)>MAX_GRID:raise ValueError('Colmeia: limite de células.')
    offsets=[(2,0),(1,1),(-1,1),(-2,0),(-1,-1),(1,-1)]
    edges=set()
    for i in range(a,b+1):
        for j in range(c,d+1):
            v=[(3*i+dx,2*j+(i%2)+dy) for dx,dy in offsets]
            for u,t in zip(v,v[1:]+v[:1]):edges.add(tuple(sorted((u,t))))
    return clipped(g, [[(x*s/2,y*math.sqrt(3)*s/2) for x,y in edge] for edge in sorted(edges)])

def gyroid(g,w,f,z):
    # Slice the nodal approximation sin(X)cos(Y)+sin(Y)cos(Z)+sin(Z)cos(X)=0.
    period=3.2*w/f; step=period/20; q=2*math.pi/period; Z=q*z
    a,b,c,d=lattice_bounds(g,step,1)
    def field(i,j):
        X=q*i*step;Y=q*j*step
        return math.sin(X)*math.cos(Y)+math.sin(Y)*math.cos(Z)+math.sin(Z)*math.cos(X)
    old=[field(i,c) for i in range(a,b+1)]; segments=[]
    for j in range(c,d):
        new=[field(i,j+1) for i in range(a,b+1)]
        for i in range(a,b):
            k=i-a; pts=[(i*step,j*step),((i+1)*step,j*step),((i+1)*step,(j+1)*step),(i*step,(j+1)*step)]
            vals=[old[k],old[k+1],new[k+1],new[k]]; crossings={}
            for edge in range(4):
                nxt=(edge+1)%4;v0,v1=vals[edge],vals[nxt]
                if (v0>=0)==(v1>=0):continue
                t=v0/(v0-v1);p,r=pts[edge],pts[nxt]
                crossings[edge]=(p[0]+t*(r[0]-p[0]),p[1]+t*(r[1]-p[1]))
            if len(crossings)==2:pairs=[tuple(crossings)]
            elif len(crossings)==4:
                # resolve saddle using analytic center sign, not a fixed diagonal.
                center=field(i+.5,j+.5)
                pairs=[(0,1),(2,3)] if (center>=0)==(vals[0]>=0) else [(0,3),(1,2)]
            else:continue
            for u,v in pairs:
                p,r=crossings[u],crossings[v]
                # round shared endpoints to eliminate floating point seam differences
                p=tuple(round(t,9) for t in p);r=tuple(round(t,9) for t in r)
                if p!=r:segments.append((p,r))
        old=new
    return clipped(g,segments)

def voronoi(g,w,f,seed):
    pitch=2*w/f; a,b,c,d=lattice_bounds(g,pitch,3)
    if (b-a+1)*(d-c+1)>18000:raise ValueError('Voronoi: limite de sementes.')
    pts=[]
    for i in range(a,b+1):
        for j in range(c,d+1):
            rng=random.Random(f'{seed}:{i}:{j}')
            pts.append(((i+.5+rng.uniform(-.35,.35))*pitch,(j+.5+rng.uniform(-.35,.35))*pitch))
    edges=voronoi_diagram(MultiPoint(pts),envelope=box(*g.bounds).buffer(pitch),edges=True)
    hit=g.intersection(edges)
    return list(lines(linemerge(hit) if hit.geom_type=='MultiLineString' else hit))

def paths(g,w,density,pattern,z,k,seed,raster,inset,rings):
    if pattern not in PATTERNS:raise ValueError('Padrão local inválido: '+str(pattern))
    if g.is_empty or density==0:return []
    f=density/100
    if density==100 or pattern=='linhas':return list(raster(g,w/f,bool(k%2)))
    if pattern=='colmeia':return honeycomb(g,w,f)
    if pattern=='giroide':return gyroid(g,w,f,z)
    if pattern=='voronoi':return voronoi(g,w,f,seed)
    if pattern=='concentrico':
        result=[];step=w/f;current=g
        for i in range(20000):
            if current.is_empty:return result
            result.extend(rings(current));current=inset(g,(i+1)*step)
        raise ValueError('Concêntrico: limite de anéis.')
    angles=[0,90] if pattern=='grade' else [0,60,120]
    result=[]
    for angle in angles:
        rotated=rotate(g,-angle,origin=(0,0))
        for p in raster(rotated,w*len(angles)/f):
            result.extend(lines(g.intersection(rotate(LineString(p),angle,origin=(0,0)))))
    return result
