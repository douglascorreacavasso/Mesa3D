"""Reproducible small test meshes; development-only numpy/trimesh dependencies."""
from pathlib import Path
import json, math, numpy as np, trimesh
OUT=Path(__file__).resolve().parents[1]/'PROGRAMA/web/testes-universais';OUT.mkdir(exist_ok=True)

def mesh(v,f):
 m=trimesh.Trimesh(vertices=v,faces=f,process=True);m.fix_normals();return m

def sweep(profile,n=96,square=False):
 # closed radial/height profile; square radius is half-width
 v=[];f=[]
 for r,z in profile:
  for i in range(n):
   if square: x,y=[(-r,-r),(r,-r),(r,r),(-r,r)][i]
   else: a=2*math.pi*i/n;x,y=r*math.cos(a),r*math.sin(a)
   v.append((x,y,z))
 for j in range(len(profile)):
  for i in range(n):
   a=j*n+i;b=j*n+(i+1)%n;c=((j+1)%len(profile))*n+(i+1)%n;d=((j+1)%len(profile))*n+i
   f.extend([(a,b,c),(a,c,d)])
 m=mesh(v,f);m.update_faces(m.nondegenerate_faces());m.remove_unreferenced_vertices();m.merge_vertices();m.fix_normals();return m

def maze():
 # 0.5mm cells: base 1 mm, raised continuous maze 0.6 mm
 cells={(i,j,0) for i in range(20) for j in range(20)}
 paths=[[(0,0),(19,0),(19,19),(0,19),(0,3),(16,3),(16,16),(3,16),(3,6),(13,6),(13,13),(6,13),(6,9),(10,9),(10,11)]]
 for path in paths:
  for (x,y),(a,b) in zip(path,path[1:]):
   for i in range(min(x,a),max(x,a)+1):
    for j in range(min(y,b),max(y,b)+1):cells.add((i,j,1))
 v=[];f=[];zs=[0,1,1.6]
 directions=[((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)]),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)])]
 for i,j,k in sorted(cells):
  for (dx,dy,dz),corners in directions:
   if (i+dx,j+dy,k+dz) in cells:continue
   a=len(v);v.extend([((i+x)*.5,(j+y)*.5,zs[k+z]) for x,y,z in corners]);f.extend([(a,a+1,a+2),(a,a+2,a+3)])
 return mesh(v,f)

def bearing():
 R=8.4; ball=1.7;gap=.38;z0=1.6;h=3.2
 # ball with flat first layer, circumferential grooves approximate spherical envelope
 zz=np.linspace(0,h,25);rad=lambda z: math.sqrt(max(0,ball**2-(z-z0)**2));
 inn=[(R-rad(z)-gap,float(z)) for z in zz];out=[(R+rad(z)+gap,float(z)) for z in zz]
 parts=[sweep([(5,0),*inn,(5,h)]),sweep([*out,(12,h),(12,0)])]
 for i in range(10):
  a=2*math.pi*i/10;m=sweep([(0,0),*[(rad(float(z)),float(z)) for z in zz],(0,h)],32);m.apply_translation([R*math.cos(a),R*math.sin(a),0]);parts.append(m)
 return trimesh.util.concatenate(parts)

def pyramid():
 # double taper: adjacent trapezoidal sections form symmetric mechanical stops; no central shaft
 h=3; slope=.7; gap=.45; wall=1.15; pitch=wall+gap; parts=[]
 for i in range(4):
  r=10-i*pitch;outer=[(r,0),(r-slope*h/2,h/2),(r,h)];inner=[(x-wall,z) for x,z in outer];parts.append(sweep(outer+inner[::-1],4,True))
 r=10-4*pitch;parts.append(sweep([(0,0),(r,0),(r-slope*h/2,h/2),(r,h),(0,h)],4,True))
 return trimesh.util.concatenate(parts)

def dome():
 # hemisphere, planar bottom; continuous curvature
 r=6;return sweep([(0,0),*[(r*math.cos(a),r*math.sin(a)) for a in np.linspace(0,math.pi/2,33)[:-1]],(0,r)])

def frame():
 # Default 0.4mm nozzle, nominal 0.45mm bead. 20mm exterior, 10mm opening, 5mm tall.
 edges=[-10,-9.55,-5.45,-5,-.225,.225,5,5.45,9.55,10]
 cells=set()
 for i in range(len(edges)-1):
  for j in range(len(edges)-1):
   x=(edges[i]+edges[i+1])/2;y=(edges[j]+edges[j+1])/2;m=max(abs(x),abs(y))
   if m>=9.55 or 5<=m<=5.45 or (abs(x)<.225 and abs(y)>=5.45) or (abs(y)<.225 and abs(x)>=5.45):cells.add((i,j))
 v=[];f=[]
 directions=[((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)]),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)])]
 for i,j in sorted(cells):
  for (dx,dy,dz),corners in directions:
   if dz==0 and (i+dx,j+dy) in cells:continue
   a=len(v);v.extend([(edges[i+x],edges[j+y],z*5) for x,y,z in corners]);f.extend([(a,a+1,a+2),(a,a+2,a+3)])
 return mesh(v,f)

spec=[('labirinto','Placa labirinto','10 × 10 × 1,6 mm','Primeira camada, linhas finas e cantos.',maze,1),('rolamento','Anel de rolamento','Ø 24 × 3,2 mm','Folgas, circularidade, esferas e movimento; experimental.',bearing,12),('piramide','Pirâmide telescópica','20 × 20 × 3 mm (recolhida)','Quadros encaixados com seção de dupla inclinação e batentes; experimental.',pyramid,5),('cupula','Mini cúpula','Ø 12 × 6 mm','Curvas em XY e Z, acabamento e camadas.',dome,1),('moldura20','Moldura conectada','20 × 20 × 5 mm','Banda vazada de 5 mm, abertura de 10 × 10 mm, quatro nervuras e paredes nominais de 0,45 mm (bico 0,4). Clique para configurar e preparar somente o G-code.',frame,1)]
rows=[]
for id,name,size,desc,fn,count in spec:
 m=fn();assert m.is_watertight,(id,'malha aberta');assert len(m.split(only_watertight=False))==count,(id,len(m.split(only_watertight=False)));assert m.volume>0
 m.export(OUT/(id+'.stl'));rows.append(dict(id=id,nome=name,dimensoes=size,objetivo=desc,arquivo=id+'.stl',componentes=count,**({'acao':'configurar-moldura'} if id=='moldura20' else {})));print(id,m.extents,len(m.faces),count)
(OUT/'catalogo.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
