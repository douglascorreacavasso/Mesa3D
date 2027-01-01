"""Synthetic offline SCAN3D path regression; no external model, port or dispatch."""
import base64, collections, hashlib, json, math, re, struct, unittest
from pathlib import Path
import numpy as np
from motores_embutidos.scan3d import fatiador as s, trajetos as t

def frame_mesh():
    # Same synthetic frame used by the cross-engine bench; no user project.
    w=.45; h=5.; shift=107.5
    bounds=sorted({0,w,5-w/2,5+w/2,10-w/2,10+w/2,15-w/2,15+w/2,20-w,20})
    def fill(x,y):
        outer=min(x,y,20-x,20-y)<w
        inner=(5-w/2<x<15+w/2 and 5-w/2<y<15+w/2 and min(abs(x-5),abs(x-15),abs(y-5),abs(y-15))<w/2)
        ribs=(abs(x-10)<w/2 or abs(y-10)<w/2) and not (5<x<15 and 5<y<15)
        return outer or inner or ribs
    cells={(i,j) for i in range(len(bounds)-1) for j in range(len(bounds)-1)
           if fill((bounds[i]+bounds[i+1])/2,(bounds[j]+bounds[j+1])/2)}
    verts=[]; vi={}; faces=[]
    def v(p):
        if p not in vi:vi[p]=len(verts);verts.append(p)
        return vi[p]
    def quad(*a):
        ids=[v(p) for p in a];faces.extend([(ids[0],ids[1],ids[2]),(ids[0],ids[2],ids[3])])
    for i,j in sorted(cells):
        x0,x1=shift+bounds[i],shift+bounds[i+1];y0,y1=shift+bounds[j],shift+bounds[j+1]
        a,b,c,d=(x0,y0,0.),(x1,y0,0.),(x1,y1,0.),(x0,y1,0.)
        A,B,C,D=(x0,y0,h),(x1,y0,h),(x1,y1,h),(x0,y1,h)
        quad(a,d,c,b);quad(A,B,C,D)
        if (i-1,j) not in cells:quad(a,A,D,d)
        if (i+1,j) not in cells:quad(b,c,C,B)
        if (i,j-1) not in cells:quad(a,b,B,A)
        if (i,j+1) not in cells:quad(d,D,C,c)
    return verts,faces

def pack_mesh(verts,faces):
    pack=lambda fmt,seq:base64.b64encode(struct.pack("<"+fmt*len(seq),*seq)).decode()
    return [{"posicoes":pack("f",[t for x,y,z in verts for t in (x,z,-y)]),"indices":pack("I",[i for face in faces for i in (face[0],face[2],face[1])])}]

SETTINGS=dict(mesa=[235,235,280],bico=.4,filamento=1.75,altura_camada=.2,primeira_camada=.2,largura_linha=.45,
 paredes=1,camadas_topo=0,camadas_base=0,preenchimento=0,padrao="linhas",retracao=1.5,vel_retracao=35,
 temp_bico=205,temp_bico_primeira=205,temp_mesa=60,vel_parede=25,vel_preenchimento=50,
 vel_viagem=100,vel_primeira=20,suporte=False,saia=False,manter_posicao=True)

def signature(text):
    """Exact undirected deposited edges + layer/Z, type, feed and rounded extrusion."""
    x=y=z=feed=0;typ=None;layer=None;edges=collections.Counter()
    for line in text.splitlines():
        if line.startswith(";TYPE:"):typ=line.split(":",1)[1]
        if line.startswith(";LAYER:"):layer=int(line.split(":",1)[1])
        words=line.partition(";")[0].split()
        if not words or words[0] not in ("G0","G1"):continue
        vals={a[0]:float(a[1:]) for a in words[1:] if a[0] in "XYZEF"}
        nx,ny,nz=vals.get("X",x),vals.get("Y",y),vals.get("Z",z)
        feed=vals.get("F",feed)
        if vals.get("E",0)>0 and (x,y)!=(nx,ny):
            p,q=sorted(((x,y),(nx,ny)))
            edges[(layer,typ,nz,p,q,int(round(vals["E"]*100000)),feed)]+=1
        x,y,z=nx,ny,nz
    return edges

class TestTrajetos(unittest.TestCase):
    def test_exact_join_and_negative_cases(self):
        a=[(0.,0.,.4),(1.,0.,.4)];b=[(2.,0.,.4),(1.,0.,.4)]
        out=t.optimize_gaps([a,b],(0,0),(2,0))
        self.assertEqual(out,[[(0.,0.,.4),(1.,0.,.4),(2.,0.,.4)]])
        for c in [[(1.,0.,.5),(2.,0.,.4)],[(1.01,0.,.4),(2.,0.,.4)],[(1.,0.,.4),(1.0001,0.,.7),(2.,0.,.4)]]:
            out=t.optimize_gaps([a,c],(0,0),(2,0))
            self.assertEqual(len(out),2)
            self.assertEqual(t._edges(out),t._edges([a,c]))
    def test_closed_and_non_gap_seams(self):
        a=[(0.,0.,.4),(1.,0.,.4)]
        b=[(1.,0.,.4),(2.,0.,.4)]
        ring=[(3.,0.),(4.,0.),(4.,1.),(3.,0.)]
        cs=[dict(z=.2,caminhos=[("vao",a),("vao",b),("parede_ext",ring)],miolo=None)]
        out=t.optimize_layers(cs)
        self.assertEqual(out[0]["caminhos"][-1],("parede_ext",ring))
        self.assertIs(cs[0]["caminhos"][2][1],ring)
        self.assertEqual(len(cs[0]["caminhos"]),3)
    def test_collinear_exact_density(self):
        a=(0,0,1000,0,1000,600);b=(1000,0,2000,0,1000,600)
        self.assertEqual(t.consolidate_exact([a,b]),[(0,0,2000,0,2000,600)])
        for c in [(1000,0,2000,0,1001,600),(1000,0,2000,1,1000,600),(1000,0,0,0,1000,600),
                  (1000,0,2000,0,1000,601),(1001,0,2000,0,1000,600)]:
            self.assertEqual(t.consolidate_exact([a,c]),[a,c])
    def test_frame_entrypoint(self):
        import pesquisa_fatiadores
        verts,faces=frame_mesh();p=pack_mesh(verts,faces)
        old=s.fatiar(p,SETTINGS)
        new=s.fatiar(p,dict(SETTINGS,otimizar_trajetos=True))
        before=pesquisa_fatiadores.inspect_candidate("SCAN3D",old["gcode"])
        after=pesquisa_fatiadores.inspect_candidate("SCAN3D",new["gcode"])
        self.assertTrue(before["candidato_estatico"]);self.assertTrue(after["candidato_estatico"])
        self.assertFalse(after["permitir_envio"])
        self.assertEqual(signature(old["gcode"]),signature(new["gcode"]))
        bm,am=before["metricas"],after["metricas"]
        self.assertEqual(bm["depositos"],10900)
        self.assertEqual(am["depositos"],10900)
        self.assertAlmostEqual(bm["retracao_comandada_mm"],1126.5)
        self.assertLess(am["retracao_comandada_mm"],bm["retracao_comandada_mm"]*.8)
        self.assertLess(am["distancia_sem_deposicao_mm"],bm["distancia_sem_deposicao_mm"]*.8)
        self.assertEqual(len(old["camadas"]),len(new["camadas"]))
        self.assertEqual(old["resumo"]["gramas"],new["resumo"]["gramas"])
        self.assertEqual([[(typ,pts) for typ,pts in c["caminhos"] if typ!="vao"] for c in old["camadas"]],
                         [[(typ,pts) for typ,pts in c["caminhos"] if typ!="vao"] for c in new["camadas"]])
        print(json.dumps({"baseline":bm,"candidate":am,"preflight":[before["preflight"]["total_alertas"],after["preflight"]["total_alertas"]],
                          "signature_equal":True,"old_paths":sum(len(c["caminhos"]) for c in old["camadas"]),
                          "new_paths":sum(len(c["caminhos"]) for c in new["camadas"]),"physical_validation":False,"dispatch":False},ensure_ascii=False))
    def test_invalid_settings(self):
        with self.assertRaises(ValueError):s.fatiar([],dict(SETTINGS,otimizar_trajetos="false"))

if __name__=="__main__":unittest.main()
