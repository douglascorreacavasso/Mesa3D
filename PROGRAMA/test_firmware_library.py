"""Firmware library contract. All communications are synthetic."""
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from firmware_library import FirmwareLibrary

DECLARED="Robin_nano_v2.0.3.c"
M115=["Firmware: "+DECLARED,"Cap:EMERGENCY_PARSER:0","ok"]
M503=["echo: Steps per unit:","echo: M92 X160.10 Y160.10 Z400.00 E410.00","ok"]

def parse(lines):
    value=next((x.split(": ",1)[1] for x in lines if x.startswith("Firmware: ")), "")
    return {"firmware_declarado":value,"firmware_familia":"MKS Robin Nano","firmware_conflito":False,"m115_ack":ack(lines)}
def ack(lines):
    return "ok" in lines and not any(x.startswith("Error") for x in lines)

class FakeConnection:
    def __init__(self):
        self.porta=object();self.trab=None;self.busy=False;self.calls=[]
        self.info={"porta":"COM7","firmware_declarado":DECLARED,"firmware_familia":"MKS Robin Nano",
                   "firmware_origem":"M115:Firmware","firmware_compatibilidade":"nao_homologada","m115_ack":True}
        self.responses={"M115":M115,"M503":M503};self.switch_after=None
    def situacao(self):
        return {"conectado":self.porta is not None,"imprimindo":self.busy,"info":self.info}
    def comando(self,command,timeout,*,expected_port):
        if self.porta is not expected_port:
            raise AssertionError("Expected exact connection")
        self.calls.append((command, timeout, expected_port))
        if self.switch_after==command:
            self.porta=object()
        return self.responses[command]

class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.lib=FirmwareLibrary(self.root,parse,ack,"3.3B")
        self.c=FakeConnection()
    def tearDown(self):
        self.tmp.cleanup()
    def consent(self):
        status=self.lib.status(self.c)
        return {"confirmado":True,"porta":status["dispositivo"]["porta"],"sessao":status["sessao"]}
    def capture(self):
        return self.lib.capture_settings(self.c,self.consent())
    def test_open_catalog_without_hardware_command(self):
        obj=self.lib.status(self.c)
        self.assertEqual(obj["dispositivo"]["firmware_declarado"],DECLARED)
        self.assertEqual(obj["pacotes_compativeis"],[])
        self.assertFalse(obj["instalacao_firmware_habilitada"])
        self.assertTrue(obj["pode_capturar"])
        self.assertIsNone(obj["dispositivo"]["placa_revisao_verificada"])
        self.assertTrue(all(not r["pacote_instalavel"] for r in obj["referencias"]))
        self.assertEqual(self.c.calls,[])
        self.assertEqual(list(self.root.iterdir()),[])
    def test_no_profile_value_can_authorize_package(self):
        self.c.info.update(modelo="BLU-3", placa="Robin Nano V1.2", drivers="4x2208")
        d=self.lib.status(self.c)
        self.assertEqual(d["pacotes_compativeis"],[])
        self.assertIsNone(d["dispositivo"]["modelo_fisico_verificado"])
        self.assertIsNone(d["dispositivo"]["drivers_verificados"])
    def test_virtual_and_busy_and_disconnected_not_eligible(self):
        self.c.info["porta"]="VIRTUAL"
        self.assertFalse(self.lib.status(self.c)["pode_capturar"])
        with self.assertRaises(ValueError): self.capture()
        self.c.info["porta"]="COM7"; self.c.busy=True
        with self.assertRaises(ValueError): self.capture()
        self.c.busy=False;self.c.porta=None
        d=self.lib.status(self.c)
        self.assertFalse(d["pode_capturar"]);self.assertTrue(d["mesa3d"]["pode_encerrar"])
        with self.assertRaises(ValueError): self.capture()
        self.assertEqual(self.c.calls,[])
    def test_explicit_boolean_consent_required(self):
        for val in (False,None,1,"true"):
            data={**self.consent(),"confirmado":val}
            with self.assertRaises(ValueError):self.lib.capture_settings(self.c,data)
        self.assertEqual(self.c.calls,[])
    def test_port_or_session_mismatch_rejected(self):
        data=self.consent()
        for altered in ({**data,"porta":"COM8"},{**data,"sessao":"wrong"}):
            with self.assertRaises(ValueError):self.lib.capture_settings(self.c,altered)
        self.c.porta=object()  # reconnect on same COM
        with self.assertRaises(ValueError):self.lib.capture_settings(self.c,data)
        self.assertEqual(self.c.calls,[])
    def test_capture_uses_only_two_exact_commands_and_four_local_artifacts(self):
        result=self.capture()
        self.assertEqual([x[0] for x in self.c.calls],["M115","M503"])
        self.assertFalse(result["flash_binario"]);self.assertFalse(result["restauravel"])
        folder=Path(result["pasta"])
        self.assertEqual(folder.parent,(self.root/"Firmware_Configuracoes").resolve())
        self.assertEqual({x.name for x in folder.iterdir()},{"identidade.json","configuracao_M503.txt","LEIA_ME.txt","manifesto.json"})
        for item in result["arquivos"]:
            content=(folder/item["nome"]).read_bytes()
            self.assertEqual(hashlib.sha256(content).hexdigest(),item["sha256"])
            self.assertEqual(len(content),item["bytes"])
            self.assertTrue(item["href"].startswith("/saida/Firmware_Configuracoes/"))
        proof=json.loads((folder/"identidade.json").read_text(encoding="utf-8"))
        self.assertEqual(proof["identidade_declarada"]["firmware_declarado"],DECLARED)
        self.assertFalse(proof["backup_flash_binario"]);self.assertFalse(proof["restauracao_automatica"])
        self.assertIn("M92", (folder/"configuracao_M503.txt").read_text(encoding="utf-8"))
        self.assertIn("NAO REENVIAR", (folder/"configuracao_M503.txt").read_text(encoding="utf-8"))
        manifest=json.loads((folder/"manifesto.json").read_text(encoding="utf-8"))
        for name, desc in manifest["arquivos"].items():
            self.assertEqual(hashlib.sha256((folder/name).read_bytes()).hexdigest(),desc["sha256"])
    def test_manual_about_note_saved_but_not_promoted(self):
        data={**self.consent(),'observacoes':{'tipo_sobre':'modelo informado','versao_sobre':'rótulo informado'}}
        result=self.lib.capture_settings(self.c,data)
        payload=json.loads((Path(result['pasta'])/'identidade.json').read_text(encoding='utf-8'))
        self.assertEqual(payload['observacoes_operador_nao_verificadas']['versao_sobre'],'rótulo informado')
        self.assertEqual(payload['identidade_declarada']['firmware_declarado'],DECLARED)
        self.assertFalse(payload['firmware_pacote_validado'])
    def test_bad_m115_or_identity_changed_never_reads_m503(self):
        for lines in (["Error","ok"],["Firmware: Changed","ok"],["ok"]):
            self.c.calls.clear();self.c.responses["M115"]=lines
            with self.assertRaises(RuntimeError): self.capture()
            self.assertEqual([x[0] for x in self.c.calls],["M115"])
            self.assertEqual(list(self.root.iterdir()),[])
    def test_bad_m503_no_export(self):
        for lines in (["ok"],["M92 X160","Error","ok"],["M92 X160"]):
            self.c.calls.clear();self.c.responses["M503"]=lines
            with self.assertRaises(RuntimeError):self.capture()
            self.assertEqual([x[0] for x in self.c.calls],["M115","M503"])
            self.assertEqual(list(self.root.iterdir()),[])
    def test_connection_changes_during_read(self):
        self.c.switch_after="M115"
        with self.assertRaises(ValueError):self.capture()
        self.assertEqual([x[0] for x in self.c.calls],["M115"])
        self.assertEqual(list(self.root.iterdir()),[])
    def test_capture_unique_no_overwrite(self):
        first=Path(self.capture()["pasta"]);second=Path(self.capture()["pasta"])
        self.assertNotEqual(first,second)
        self.assertTrue(first.is_dir());self.assertTrue(second.is_dir())
        self.assertFalse(any(x.name.startswith(".mesa3d-captura-") for x in first.parent.iterdir()))
    def test_symlink_destination_is_rejected(self):
        with tempfile.TemporaryDirectory() as external:
            try:(self.root/"Firmware_Configuracoes").symlink_to(external,target_is_directory=True)
            except OSError:self.skipTest("Test runner does not allow symlinks")
            with self.assertRaises(ValueError):self.capture()
            self.assertEqual(list(Path(external).iterdir()),[])

if __name__=="__main__":
    unittest.main()
