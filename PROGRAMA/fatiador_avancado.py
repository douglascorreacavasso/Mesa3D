"""Experimental planar preview; never a machine postprocessor. Requires Shapely."""
import math, collections
from fatiador_local import decode, contours, MARKER
try:
    from shapely.geometry import Polygon, GeometryCollection, LineString
    from shapely.ops import unary_union
    AVAILABLE=True
except (ImportError, OSError):
    AVAILABLE=False


def polygons(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from polygons(p)


def region(loops):
    # Even-odd parity gives holes and nested islands regardless of mesh winding.
    ps=[Polygon(p) for p in loops]
    if any(not p.is_valid or p.area<=1e-10 for p in ps):raise ValueError('Contorno inválido; repare a malha.')
    g=GeometryCollection()
    for p in ps:
        if not g.is_empty and g.boundary.intersects(p.boundary):raise ValueError('Contornos se cruzam ou se tocam; repare a malha.')
        g=g.symmetric_difference(p)
    return g


def inset(g,d):return g.buffer(-d,join_style=2,mitre_limit=2) if d else g


def rings(g):
    for p in polygons(g):
        for ring in [p.exterior,*p.interiors]:yield list(ring.coords)


def raster(g,spacing,swap=False):
    if g.is_empty:return
    x0,y0,x1,y1=g.bounds
    lo,hi=(x0,x1) if swap else (y0,y1)
    # Center scanlines across the bounding box, ensure at least one scanline.
    count=max(1,math.ceil((hi-lo)/spacing)); pitch=(hi-lo)/count
    if count>20000:raise ValueError('Limite de linhas de preenchimento excedido.')
    for i in range(count):
        t=lo+(i+.5)*pitch
        line=LineString([(t,y0-1),(t,y1+1)] if swap else [(x0-1,t),(x1+1,t)])
        hit=g.intersection(line)
        def lines(q):
            if q.geom_type=='LineString' and q.length>1e-6:yield list(q.coords)
            elif hasattr(q,'geoms'):
                for child in q.geoms:yield from lines(child)
        parts=sorted(lines(hit),key=lambda p:min(v[int(swap)] for v in p))
        if i%2:parts.reverse()
        for path in parts:
            if (path[0][int(swap)]>path[-1][int(swap)]) != bool(i%2):path.reverse()
            yield path


def exposed(g,sections,k,n,direction):
    # A point is interior only if it is covered at every requested neighboring section.
    if not n:return GeometryCollection()
    covered=g
    for j in range(1,n+1):
        idx=k+j*direction
        if idx<0 or idx>=len(sections):return g
        covered=covered.intersection(sections[idx])
        if covered.is_empty:return g
    return g.difference(covered)


def fatiar(pecas,ajustes):
    if not AVAILABLE:raise ValueError('Motor avançado requer Shapely. Consulte docs/DOCUMENTACAO_COMPLETA.md; o motor local simples continua disponível.')
    if not 1<=len(pecas)<=32:raise ValueError('Use de 1 a 32 peças.')
    a=dict(ajustes)
    def num(k,d,lo,hi,integer=False):
        x=float(a.get(k,d))
        if not math.isfinite(x) or not lo<=x<=hi or (integer and not x.is_integer()):raise ValueError('Parâmetro inválido: '+k)
        return int(x) if integer else x
    h=num('altura_camada',.2,.05,1);w=num('largura_linha',.45,.15,2);diam=num('filamento',1.75,.5,4);density=num('preenchimento',15,0,100)
    from preenchimentos import PATTERNS, paths as infill_paths
    pattern=a.get('padrao_local',a.get('padrao','linhas')); fallback=pattern=='cubico' and 'padrao_local' not in a
    if fallback:pattern='linhas'
    # Custom pattern identifiers validated together with regional settings below.
    seed=num('semente_voronoi',42,0,2147483647,True)
    walls=num('paredes',3,0,12,True);topn=num('camadas_topo',4,0,30,True);botn=num('camadas_base',4,0,30,True)
    speed=num('vel_parede',40,1,300);travel=num('vel_viagem',100,1,400);mat=num('densidade_material',1.24,.1,10)
    mesa=list(map(float,a.get('mesa',[235,235,280])))
    if len(mesa)!=3 or not all(math.isfinite(x) and 1<=x<=2000 for x in mesa):raise ValueError('Mesa inválida.')
    from regioes_infill import validate,partition,generate,Metrics
    tiles,regions,base,load=validate(a,mesa,pattern,density)
    metrics=Metrics(load); regional={}; local_metrics={}
    meshes=[decode(p) for p in pecas];vs=[p for v,f in meshes for p in v]
    if any(x<-.0001 or x>mesa[i]+.0001 for p in vs for i,x in enumerate(p)):raise ValueError('Peça fora da bancada.')
    top=max(p[2] for p in vs);n=math.ceil(top/h)
    if not 1<=n<=2500 or sum(len(f) for v,f in meshes)*n>12_000_000:raise ValueError('Limite de complexidade excedido.')
    sections=[];heights=[]
    for k in range(n):
        thick=min(h,top-k*h);z=k*h+thick/2;heights.append(thick)
        gs=[region(contours(v,f,z)) for v,f in meshes]
        merged=unary_union(gs)
        if sum(g.area for g in gs)-merged.area>1e-6:raise ValueError('Peças sobrepostas; separe ou una as malhas antes de fatiar.')
        sections.append(merged)
    support_enabled=a.get('suporte',False)
    if not isinstance(support_enabled,bool):raise ValueError('suporte deve ser booleano.')
    support_info=None; support_regions=None
    if support_enabled:
        from suportes import plan
        mode=a.get('tipo_suporte_local','normal')
        sa=num('angulo_suporte',45,5,90); sd=num('densidade_suporte',20,5,100)
        sx=num('folga_xy_suporte',a.get('folga_suporte',.3),0,5); sz=num('folga_z_suporte',a.get('folga_suporte',.2),0,5)
        branch=num('angulo_ramo_suporte',25,0,45); si=num('interface_suporte',2,0,10,True)
        support_regions,interfaces,support_info=plan(sections,h,w,mesa,mode=mode,angle=sa,xy=sx,z=sz,branch_angle=branch,interface=si)
        support_info['tipo']=mode
    L=[MARKER,'; PREVIA GEOMETRICA AVANCADA; sem comandos termicos ou homing','G90','M83'];e=0.;seconds=0.;last=None;layers=0;lengths=collections.defaultdict(float);thin=0; sparse_area=0.; sparse_volume=0.; sparse_empty=0; work=0
    for k,g in enumerate(sections):
        if g.is_empty and (support_regions is None or support_regions[k].is_empty):continue
        thick=heights[k];zout=k*h+thick
        paths=[]
        for j in range(walls if not g.is_empty else 0):
            inner=inset(g,(j+.5)*w)
            if inner.is_empty:
                thin+=1;break
            paths.extend(('External perimeter' if j==0 else 'Perimeter',p) for p in rings(inner))
        core=inset(g,(walls+.5)*w)
        toparea=core.intersection(exposed(g,sections,k,topn,1))
        basearea=core.intersection(exposed(g,sections,k,botn,-1)).difference(toparea)
        sparse=core.difference(toparea.union(basearea))
        for typ,area in [('Top solid infill',toparea),('Solid infill',basearea)]:
            paths.extend((typ,p) for p in raster(area,w,bool(k%2)))
        sparse_area+=sparse.area*thick
        if not sparse.is_empty:
            used=GeometryCollection(); had_paths=False; expected=False
            for idx,area,settings in partition(sparse,k*h+thick/2,regions,base):
                pat,den,angle=settings
                stats=regional.setdefault(idx,dict(regiao=idx,padrao=pat,densidade=den,angulo=angle,volume_core_mm3=0.,volume_estimado_mm3=0.,comprimento_mm=0.))
                stats['volume_core_mm3']+=area.area*thick
                if not den:continue
                expected=True
                if pat=='giroide' and den<100:
                    x0,y0,x1,y1=area.bounds;step=3.2*w/(den/100)/20
                    work+=(math.ceil((x1-x0)/step)+4)*(math.ceil((y1-y0)/step)+4)*(2 if angle else 1)
                    if work>8_000_000:raise ValueError('Gyroid: limite total de amostras excedido.')
                ip=generate(area,settings,tiles,w,k*h+thick/2,k,seed,raster,inset,rings)
                if regions and ip:
                    # Shared boundary lines belong to the highest priority region.
                    from preenchimentos import lines
                    geom=unary_union([LineString(p) for p in ip]);ip=list(lines(geom.difference(used)));used=used.union(geom)
                length=sum(math.dist(p,q) for path in ip for p,q in zip(path,path[1:]));vol=length*w*thick
                sparse_volume+=vol;stats['volume_estimado_mm3']+=vol;stats['comprimento_mm']+=length
                metrics.add(ip);local_metrics.setdefault(idx,Metrics(load)).add(ip);had_paths|=bool(ip);paths.extend(('Internal infill',p) for p in ip)
            if expected and not had_paths:sparse_empty+=1
        if support_regions is not None and not support_regions[k].is_empty:
            sg=inset(support_regions[k],w/2)
            interface_region=sg.intersection(interfaces[k]); body=sg.difference(interface_region)
            if mode=='ramificado':paths.extend(('Support material',p) for p in rings(sg))
            paths.extend(('Support material',p) for p in raster(body,w*100/sd,bool(k%2)))
            paths.extend(('Support material interface',p) for p in raster(interface_region,w,bool(k%2)))
        if not paths:thin+=1;continue
        layers+=1;L.extend([f';LAYER_CHANGE\n;Z:{zout:.5f}',f';HEIGHT:{thick:.5f}',f';WIDTH:{w:.5f}'])
        for typ,path in paths:
            if len(L)+len(path)>250000:raise ValueError('Limite de trajetórias excedido.')
            x,y=path[0];L.extend([';TYPE:'+typ,f'G0 X{x:.5f} Y{y:.5f} Z{zout:.5f} F{travel*60:.0f}'])
            if last:seconds+=math.dist(last,(x,y,zout))/travel
            for p,q in zip(path,path[1:]):
                dist=math.dist(p,q);extr=dist*w*thick/(math.pi*(diam/2)**2);e+=extr;lengths[typ]+=dist;seconds+=dist/speed
                L.append(f'G1 X{q[0]:.5f} Y{q[1]:.5f} E{extr:.6f} F{speed*60:.0f}')
            last=(*path[-1],zout)
    if not lengths:raise ValueError('Nenhuma trajetória válida; peça fina demais para a largura selecionada.')
    avisos=['Prévia avançada: paredes de largura fixa, regiões sólidas locais e preenchimento '+pattern+'.','Densidade nominal: a estimativa por comprimento de linhas não desconta sobreposições nem certifica resistência. Sem retração, ancoragem de linhas ou validação física.']
    if regions or tiles:avisos.append('Regiões afetam somente núcleo esparso; última região vence. Desenhos personalizados usam passo de referência a 20%; densidade não calibrada. Transições não têm ancoragem física.')
    if fallback:avisos.append('Cúbico ainda não implementado no motor local; aplicado linhas.')
    if density==100 and pattern!='linhas':avisos.append('A 100% é aplicado preenchimento em linhas.')
    if sparse_empty:avisos.append(f'{sparse_empty} camada(s) com região interna sem linhas; revise a densidade e o padrão.')
    if support_info is not None:
        avisos.append('Suportes experimentais ancorados somente na mesa; sem pontes automáticas ou certificação de estabilidade. Área de balanço sem cobertura geométrica: %.2f mm² (soma por camada; não mede contato de linhas).'%support_info['area_sem_cobertura_mm2'])
        if mode=='ramificado':avisos.append('Modo ramificado: afunilamento e convergência locais; não é algoritmo orgânico completo.')
        if not a.get('suporte_so_mesa',True):avisos.append('Suportes sobre a peça não implementados; aplicado somente na mesa.')
    if thin:avisos.append(f'{thin} ocorrência(s) de região estreita ou parede não gerada; revise a peça.')
    for idx,stat in regional.items():
        stat['alinhamento_xy']=local_metrics[idx].report()['alinhamento'] if idx in local_metrics else None
    return dict(gcode='\n'.join(L)+'\n',resumo=dict(camadas=layers,gramas=round(e*math.pi*(diam/2)**2*mat/1000,3),filamento_m=e/1000,tempo_s=seconds,comprimento_por_tipo_mm=dict(lengths),ocorrencias_finas=thin,suportes=support_info,analise_direcional=dict(direcao_carga=load,**metrics.report(),aviso="Índice geométrico XY, não resistência, tensão ou FEA."),regioes_infill=list(regional.values()),preenchimento_local=dict(padrao=pattern,efetivo='linhas' if density==100 else pattern,densidade_nominal=density,semente=seed,volume_core_mm3=sparse_area,volume_estimado_mm3=sparse_volume,densidade_estimada_pct=round(100*sparse_volume/sparse_area,2) if sparse_area else None,camadas_sem_linhas=sparse_empty)),ajustes=a,experimental=True,avisos=avisos)
