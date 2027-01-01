"""Synthetic only. No hardware, real jobs or actual hardware profile changes."""
import unittest,sys,types,tempfile
from pathlib import Path
if sys.platform=="win32":
    native=types.ModuleType("serial_windows_native")
    def forbidden(*a,**kw):raise AssertionError("hardware forbidden")
    native.Porta=native.listar_portas=forbidden
    sys.modules["serial_windows_native"]=native
import gcode_preflight as gp
import dimensional_receipt as dr
import post_flash as pf
from printer_setup import PrintJournal

def sample(n=10,off=.19,relative=False):
    lines=["G21","G90","G28","M83","M109 S200",";TYPE:Custom","G1 X10 Y10 Z0.47","G1 X20 Y10 E1"]
    prev=.47
    for i in range(n):
        z=.3*(i+1)+off
        lines+=[";LAYER_CHANGE",";TYPE:Outer wall"]
        if relative:
            lines+=["G91","M83",f"G1 Z{z-prev:.6f}","G1 X1 E0.2","G1 X-1 E0.2","G90","M83"]
        else:lines +=[f"G1 Z{z:.6f}","G1 X21 E0.2","G1 X20 E0.2"]
        prev=z
    lines+=["G1 Z53.19","M104 S0","M140 S0",f"; max_z_height = {n*.3:.6f}","; layer_height = 0.30","; initial_layer_print_height = 0.30"]
    return "\n".join(lines)+"\n"

class Tests(unittest.TestCase):
    def geom(self,t):return gp.audit(t)["geometria_nominal"]
    def test_10(self):
        r=gp.audit(sample());g=r["geometria_nominal"]
        self.assertTrue(r["aprovado_estatico"]);self.assertEqual(g["camadas_objeto"],10)
        self.assertEqual(g["altura_nominal_declarada_mm"],3);self.assertEqual(g["plano_objeto_primeiro_mm"],.49);self.assertEqual(g["plano_objeto_ultimo_mm"],3.19)
        self.assertEqual(g["planos_auxiliares_mm"],[.47]);self.assertEqual(g["offset_constante_inferido_mm"],.19)
        self.assertEqual(g["estado"],"nominal_coerente");self.assertEqual(r["limites_mm"][1][2],53.19)
    def test_30(self):
        g=self.geom(sample(30));self.assertEqual(g["camadas_objeto"],30);self.assertEqual(g["plano_objeto_ultimo_mm"],9.19);self.assertEqual(g["altura_nominal_declarada_mm"],9)
    def test_relative(self):
        for n in (10,30):self.assertEqual(self.geom(sample(n,relative=True)),self.geom(sample(n)))
    def test_zero_and_negative_offset(self):
        for off in (0,-.1):
            g=self.geom(sample(off=off));self.assertEqual(g["offset_constante_inferido_mm"],off);self.assertEqual(g["estado"],"nominal_coerente")
    def test_inch_unsupported(self):
        r=gp.audit(sample().replace("G21","G20"));self.assertFalse(r["aprovado_estatico"]);self.assertIn("G20",r["comandos_nao_analisados"]);self.assertEqual(r["geometria_nominal"]["estado"],"hold")
    def test_unit_switch(self):
        r=gp.audit(sample().replace("G1 X21","G20\nG1 X21",1));self.assertFalse(r["aprovado_estatico"])
    def test_unknown_purge(self):
        g=self.geom(sample().replace(";TYPE:Custom","; unknown startup"));self.assertEqual(g["estado"],"hold");self.assertEqual(g["planos_sem_tipo_mm"],[.47])
    def test_aux_never_counts(self):
        for typ in ("Skirt/Brim","Support","Prime tower"):
            g=self.geom(sample().replace(";TYPE:Custom",";FEATURE:"+typ));self.assertEqual(g["camadas_objeto"],10);self.assertEqual(g["planos_auxiliares_mm"],[.47])
    def test_unknown_midlayers(self):
        g=self.geom(sample().replace(";TYPE:Outer wall",";TYPE:Unrecognized",1));self.assertEqual(g["estado"],"hold")
    def test_missing_or_conflicting_nominal(self):
        for text in (sample().replace("; max_z_height = 3.000000",""),sample()+"; max_z_height = 9\n",sample()+"; first_layer_height = 0.4\n",sample().replace("Z3.190000","Z3.290000")):
            self.assertEqual(self.geom(text)["estado"],"hold")
    def test_guard(self):
        for title in ("moldura20.stl","20270101_120000_moldura-20.gcode","moldura_conectada","moldura_teste","economica20-20mm","contorno20","moldura_de_calibração","moldura20-custom"):
            self.assertTrue(pf.is_calibration_frame_request({"pecas":[{"nome":title}]}),title)
        for title in ("GEAR BALL B única com contorno quadrado20mm","GEAR_B_contorno20","gear ball moldura20 custom","gear moldura20mm"):
            self.assertFalse(pf.is_calibration_frame_gcode("; printing object "+title+"\n"+sample(),title),title)
        for text in ("; Mesa3D - moldura20 20 x 20 x 0.40 mm","; printing object moldura20.stl","; MESA3D_CALIBRATION_FRAME","; object name: contorno20.gcode"):
            self.assertTrue(pf.is_calibration_frame_gcode(sample()+text),text)
        self.assertTrue(pf.is_calibration_frame_gcode("; filler\n"*30000+"; Mesa3D - moldura 20 x 20 x 0.40 mm"))
    def test_source_provenance_and_invalid_metadata(self):
        import hashlib
        digest=hashlib.sha256(sample().encode()).hexdigest()
        self.assertEqual(self.geom(sample()+"; max_z_height = "+"9"*500+"\n")["estado"],"hold")
        with tempfile.TemporaryDirectory() as d:
            j=PrintJournal(Path(d)/"synthetic.sqlite")
            for val,expected in ((digest,digest),("a"*64,"a"*64),("invalid",None)):
                i=j.start(sample(),"synthetic",{"mesa_configurada":[235,235,280],"mesa3d_proveniencia_envio":{"sha256_origem":val,"sha256_envio":digest}},1)
                self.assertEqual(dr.receipt(j,i,gp.audit)["sha256_origem_registrado"],expected)
    def test_feedback_append_only(self):
        with tempfile.TemporaryDirectory() as d:
            j=PrintJournal(Path(d)/"synthetic.sqlite");i=j.start(sample(),"synthetic",{"mesa_configurada":[235,235,280]},3)
            r=dr.receipt(j,i,gp.audit);self.assertFalse(r["envio_integral"]);self.assertIsNone(r["sha256_origem_registrado"])
            data=dict(id=i,sha256=r["sha256"],fria=True,medidas_mm=[1,1.01,1.02],resolucao_mm=.01,tolerancia_mm=.1)
            with self.assertRaises(ValueError):dr.feedback(j,data,gp.audit)
            j.progress(i,3,"sent")
            for bad in (dict(data,fria=False),dict(data,sha256="0"*64),dict(data,medidas_mm=[3,3,float("nan")]),dict(data,resolucao_mm=.2)):
                with self.assertRaises(ValueError):dr.feedback(j,bad,gp.audit)
            before=j.detail(i)
            a=dr.feedback(j,data,gp.audit);self.assertEqual(a["estado_medicao"],"medido_divergente");self.assertFalse(a["calibracao_automatica"])
            b=dr.feedback(j,dict(data,medidas_mm=[3,3.02,2.99]),gp.audit);self.assertEqual(b["estado_medicao"],"medido_compativel")
            self.assertEqual(before,j.detail(i))
            with j.db() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM dimensional_feedback").fetchone()[0],2)
if __name__=="__main__":unittest.main()
