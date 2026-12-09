"""Mesa 3D: independent planar geometry preview, NOT a physical print postprocessor."""
import base64, struct, math, collections
MARKER = '; MESA3D_SIMULACAO_NAO_IMPRIMIR'

def decode(p):
    def unpack(key, fmt):
        raw=base64.b64decode(p[key],validate=True)
        if not raw or len(raw)%4 or len(raw)>24_000_000: raise ValueError('Malha inválida ou grande demais.')
        return [x[0] for x in struct.iter_unpack('<'+fmt,raw)]
    v=unpack('posicoes','f'); ix=unpack('indices','I')
    if len(v)%3 or len(ix)%3 or max(ix)>=len(v)//3 or not all(math.isfinite(x) for x in v): raise ValueError('Índices ou coordenadas inválidos.')
    vs=[(v[i],-v[i+2],v[i+1]) for i in range(0,len(v),3)]
    return vs,[tuple(ix[i:i+3]) for i in range(0,len(ix),3)]

def contours(v, faces,z):
    # Half-open plane crossing; quantize only for stitching, in mm.
    edges=set(); adj=collections.defaultdict(set)
    for f in faces:
        pts=[]
        for i,j in ((0,1),(1,2),(2,0)):
            a,b=v[f[i]],v[f[j]]
            if (a[2]<=z<b[2]) or (b[2]<=z<a[2]):
                t=(z-a[2])/(b[2]-a[2]);pts.append(tuple(round(a[k]+t*(b[k]-a[k]),5) for k in (0,1)))
        if len(pts)==2 and pts[0]!=pts[1]:
            a,b=sorted(pts);edge=(a,b)
            if edge in edges: raise ValueError('Segmento duplicado na seção; repare a malha.')
            edges.add(edge);adj[a].add(b);adj[b].add(a)
    if any(len(x)!=2 for x in adj.values()):raise ValueError('Seção aberta ou ramificada; repare a malha.')
    loops=[]
    while edges:
        start,cur=min(edges);prev=start;loop=[start,cur];edges.remove((start,cur))
        while cur!=start:
            nxt=next(x for x in adj[cur] if x!=prev);edge=tuple(sorted((cur,nxt)))
            if edge not in edges:raise ValueError('Contorno inconsistente.')
            edges.remove(edge);loop.append(nxt);prev,cur=cur,nxt
        loops.append(loop)
    return loops

def raster(loops,spacing,swap=False):
    ls=[[(y,x) if swap else (x,y) for x,y in p] for p in loops];pts=[p for l in ls for p in l]
    if not pts:return
    low,high=min(p[1] for p in pts),max(p[1] for p in pts)
    y=low+spacing/2; row=0
    while y<high:
        xs=[]
        for l in ls:
            for a,b in zip(l,l[1:]):
                if min(a[1],b[1])<=y<max(a[1],b[1]):xs.append(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]))
        xs.sort()
        if len(xs)%2:raise ValueError('Paridade inválida no preenchimento.')
        pairs=list(zip(xs[::2],xs[1::2]));pairs=pairs if row%2==0 else [(b,a) for a,b in reversed(pairs)]
        for a,b in pairs:
            if abs(b-a)>1e-5:yield [(y,a),(y,b)] if swap else [(a,y),(b,y)]
        row+=1;y=low+spacing*(row+.5)

def fatiar(pecas,ajustes):
    if not 1<=len(pecas)<=32:raise ValueError('Use de 1 a 32 peças.')
    a=dict(ajustes)
    def number(k,d,lo,hi):
        x=float(a.get(k,d))
        if not math.isfinite(x) or not lo<=x<=hi:raise ValueError('Parâmetro inválido: '+k)
        return x
    h=number('altura_camada',.2,.05,1);w=number('largura_linha',.45,.15,2);diam=number('filamento',1.75,.5,4);density=number('preenchimento',15,0,100);speed=number('vel_parede',40,1,300);travel=number('vel_viagem',100,1,400);mat=number('densidade_material',1.24,.1,10)
    mesa=a.get('mesa',[235,235,280]);
    if len(mesa)!=3 or not all(math.isfinite(float(x)) and 1<=float(x)<=2000 for x in mesa):raise ValueError('Mesa inválida.')
    mesa=list(map(float,mesa));meshes=[decode(p) for p in pecas];vs=[p for v,f in meshes for p in v]
    if any(x<-.0001 or x>mesa[i]+.0001 for p in vs for i,x in enumerate(p)):raise ValueError('Peça fora da bancada.')
    top=max(p[2] for p in vs); n=math.ceil(top/h)
    if not 1<=n<=2500 or sum(len(f) for v,f in meshes)*n>12_000_000:raise ValueError('Limite de complexidade do motor de prévia excedido.')
    L=[MARKER,'; Sem comandos térmicos, homing ou pós-processamento físico','G90','M83'];e=0;length=0;layers=0;last=None;seconds=0
    for k in range(n):
        thick=min(h,top-k*h);z=k*h+thick/2;zout=k*h+thick;paths=[]
        for v,f in meshes:
            loops=contours(v,f,z);paths.extend(('External perimeter',p) for p in loops)
            if density:paths.extend(('Internal infill',p) for p in raster(loops,w*100/density,k%2==1))
        if not paths:continue
        layers+=1;L.append(f';LAYER_CHANGE\n;Z:{zout:.5f}')
        for typ,path in paths:
            if len(L)>250000:raise ValueError('Limite de trajetórias excedido.')
            L.append(';TYPE:'+typ);x,y=path[0];L.append(f'G0 X{x:.5f} Y{y:.5f} Z{zout:.5f} F{travel*60:.0f}')
            if last:seconds+=math.dist(last,(x,y,zout))/travel
            for p,q in zip(path,path[1:]):
                dist=math.dist(p,q);extr=dist*w*thick/(math.pi*(diam/2)**2);e+=extr;length+=dist;seconds+=dist/speed
                L.append(f'G1 X{q[0]:.5f} Y{q[1]:.5f} E{extr:.6f} F{speed*60:.0f}')
            last=(*path[-1],zout)
    if not length:raise ValueError('Nenhuma trajetória válida.')
    return dict(gcode='\n'.join(L)+'\n',resumo=dict(camadas=layers,gramas=round(e*math.pi*(diam/2)**2*mat/1000,3),filamento_m=e/1000,tempo_s=seconds),ajustes=a,experimental=True,avisos=['Prévia geométrica: um contorno sem offset e raster ideal.','Não calcula paredes múltiplas, topo/base, suportes, retração ou segurança física.'])
