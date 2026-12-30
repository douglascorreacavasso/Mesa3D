"""Synthetic firmware M115 and fail-closed operation contracts; no physical port access."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import impressoras as imp
import printer_setup as setup

# Firmware and selected capability declarations as vocabulary fixtures. No
# physical coordinates, device identifier or local connection/session is used.
ROBIN = ["Firmware: Robin_nano_v2.0.3.c", "Cap:SERIAL_XON_XOFF:0",
         "Cap:EEPROM:1", "Cap:VOLUMETRIC:1", "Cap:AUTOREPORT_TEMP:1",
         "Cap:PROGRESS:0", "Cap:PRINT_JOB:1", "Cap:AUTOLEVEL:1",
         "Cap:Z_PROBE:1", "Cap:LEVELING_DATA:1", "Cap:BUILD_PERCENT:0",
         "Cap:SOFTWARE_POWER:0", "Cap:TOGGLE_LIGHTS:0",
         "Cap:CASE_LIGHT_BRIGHTNESS:0", "Cap:EMERGENCY_PARSER:0", "ok"]


class IdentityTests(unittest.TestCase):
    def test_robin_factory_header_is_not_marlin(self):
        got = imp.ler_m115(ROBIN)
        self.assertEqual(got["firmware"], "Robin_nano_v2.0.3.c")
        self.assertEqual(got["versao"], "Robin_nano_v2.0.3.c")
        self.assertEqual(got["firmware_declarado"], "Robin_nano_v2.0.3.c")
        self.assertEqual(got["firmware_familia"], "MKS Robin Nano")
        self.assertEqual(got["firmware_origem"], "M115:Firmware")
        self.assertEqual(got["firmware_compatibilidade"], "nao_homologada")
        self.assertTrue(got["m115_ack"])
        self.assertEqual(got["modelo"], "")
        self.assertIsNone(got["mesa"])
        self.assertFalse(got["firmware_conflito"])

    def test_all_capability_declarations_are_not_compatibility_proof(self):
        got = imp.ler_m115(ROBIN)
        caps = got["firmware_capacidades"]
        self.assertEqual(len(caps), 14)
        for key in ("AUTOLEVEL","Z_PROBE","PRINT_JOB","AUTOREPORT_TEMP"):
            self.assertEqual(caps[key], 1)
        self.assertEqual(caps["EMERGENCY_PARSER"], 0)
        self.assertEqual(got["firmware_capacidades_origem"], "declaracoes_m115")
        self.assertEqual(got["firmware_compatibilidade"], "nao_homologada")

    def test_marlin_standard_dialect_still_recognized(self):
        got = imp.ler_m115(["FIRMWARE_NAME:Marlin 2.1.2 SOURCE_CODE_URL:https://example.org/Marlin MACHINE_TYPE:Ender-3 V2 EXTRUDER_COUNT:1", "ok"])
        self.assertEqual(got["firmware"], "Marlin")
        self.assertEqual(got["firmware_declarado"], "Marlin 2.1.2")
        self.assertEqual(got["firmware_compatibilidade"], "marlin_declarado")
        self.assertEqual(got["mesa"], [220, 220, 250])

    def test_unknown_or_fake_marlin_declaration_not_promoted(self):
        for lines in (
            ["echo: FIRMWARE_NAME:Marlin 2.1","ok"],
            ["FIRMWARE_NAME:Other SOURCE_CODE_URL:https://example.org/Marlin","ok"],
            ["FIRMWARE_NAME:Marlin-compatible","ok"],
            ["Firmware: Marlin 2.0","ok"],
            ["FIRMWARE_NAME:Foo Marlin 2.0","ok"],
        ):
            with self.subTest(lines=lines):
                self.assertNotEqual(imp.ler_m115(lines)["firmware"], "Marlin")

    def test_contradictory_identities_never_enable_marlin(self):
        got = imp.ler_m115(["FIRMWARE_NAME:Marlin 2.1", *ROBIN])
        self.assertTrue(got["firmware_conflito"])
        self.assertNotEqual(got["firmware"], "Marlin")
        self.assertEqual(got["firmware_declaracoes"], ["Marlin 2.1","Robin_nano_v2.0.3.c"])
        self.assertEqual(got["firmware_compatibilidade"], "nao_homologada")

    def test_conflicting_capability_removed(self):
        got = imp.ler_m115([*ROBIN, "Cap:PRINT_JOB:0", "Cap:PRINT_JOB:1", "Cap:INVALID:2"])
        self.assertNotIn("PRINT_JOB", got["firmware_capacidades"])
        self.assertNotIn("INVALID", got["firmware_capacidades"])
        self.assertEqual(got["firmware_capacidades_conflitantes"], ["PRINT_JOB"])

    def test_no_ack_or_error_not_success(self):
        for lines in (ROBIN[:-1], [*ROBIN, "Error:M115 failed"]):
            got = imp.ler_m115(lines)
            self.assertEqual(got["firmware_declarado"], "Robin_nano_v2.0.3.c")
            self.assertFalse(got["m115_ack"])
            self.assertEqual(got["firmware_compatibilidade"], "nao_homologada")

    def test_probe_in_memory_only(self):
        fake = Mock()
        fake.esperar.return_value = ["start"]
        fake.ler_linhas.side_effect = [["ok T:42 /0 B:25 /0"], ROBIN]
        with patch.object(imp.SW, "Porta", return_value=fake) as opener:
            got = imp.sondar_porta({"porta":"COM7"})
        opener.assert_called_once_with("COM7",115200)
        fake.escrever.assert_called_once_with("\nM115\n")
        fake.fechar.assert_called_once()
        self.assertEqual(got["firmware"], "Robin_nano_v2.0.3.c")
        self.assertTrue(got["m115_ack"])

    def test_non_printer_boot_is_identified_without_gcode(self):
        fake=Mock()
        fake.esperar.return_value=["Grbl 1.1h ['_and_never_starts_real_thread(self):
        fake = Mock()
        fake.escrever.side_effect = lambda text:len(text.encode("ascii"))
        fake.ler_linhas.side_effect = [[], ROBIN]
        connection = imp.Conexao()
        with patch.object(imp.SW, "Porta", return_value=fake), patch.object(imp.threading,"Thread") as thread:
            try:
                info = connection.conectar("COM7",115200)
                self.assertEqual(info["firmware"],"Robin_nano_v2.0.3.c")
                self.assertEqual(info["firmware_familia"],"MKS Robin Nano")
                self.assertFalse(info["firmware_conflito"])
                self.assertEqual(info["firmware_capacidades"]["EMERGENCY_PARSER"],0)
                self.assertEqual(info["firmware_compatibilidade"],"nao_homologada")
                fake.escrever.assert_called_once_with("M115\n")
                thread.return_value.start.assert_called_once()  # mock only
            finally:
                connection.desconectar()


def vendor_info():
    return {"porta":"COM7", "mesa_configurada":[235,235,280], **imp.ler_m115(ROBIN)}
def fake_connection():
    conn=Mock()
    conn.info=vendor_info()
    conn.trab=None
    conn.situacao.return_value={"conectado":True,"imprimindo":False,"info":conn.info}
    return conn


class GuardTests(unittest.TestCase):
    def test_manual_only_exact_read_only_allowlist(self):
        info=vendor_info()
        for cmd in ("M115","m105"," M114 ","M119","M503"):
            self.assertTrue(setup.manual_command_allowed(info,cmd),cmd)
        for cmd in ("G28","G1 X1","M104 S200","M500","M502","M112","M115\nG1 X1","M503 S1","M105 M104"):
            self.assertFalse(setup.manual_command_allowed(info,cmd),cmd)

    def test_existing_marlin_and_virtual_still_authorized_by_existing_gate(self):
        self.assertTrue(setup.manual_command_allowed({"porta":"COM2","firmware":"Marlin"},"G1 X1"))
        self.assertTrue(setup.manual_command_allowed({"porta":"VIRTUAL"},"G1 X1"))

    def test_active_setup_guard_strict_despite_confirmed_profile(self):
        conn=fake_connection()
        base={"porta":"COM7","cartesiana":True,"confirmado":True,"mesa":[235,235,280],
              "homing_confirmado":True,"bico_livre":True}
        for action in ("movimento","extrusao"):
            with self.assertRaisesRegex(ValueError,"Robin_nano_v2.0.3.c"):
                setup.setup_action(conn,{**base,"acao":action,"eixo":"X"})
        conn.comando.assert_not_called()

    def test_readonly_setup_identify_remains_supported(self):
        conn=fake_connection()
        conn.comando.return_value=["ok"]
        self.assertIn("resposta",setup.setup_action(conn,{"porta":"COM7","acao":"identificar"}))
        self.assertEqual([c.args[0] for c in conn.comando.call_args_list],["M115","M105","M114"])

    def test_server_routes_fail_closed_without_importing_server(self):
        # Compile only the exact production functions; importing the server
        # would start unrelated databases / infrastructure. No physical device.
        source=Path(__file__).with_name("servidor.py")
        tree=ast.parse(source.read_text(encoding="utf-8"))
        wanted={"_comando","verificar_envio"}
        selected=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in wanted]
        self.assertEqual({node.name for node in selected},wanted)
        conn=fake_connection(); audit=Mock()
        module=ast.Module(body=selected,type_ignores=[])
        env={"CON":conn,"printer_setup":setup,"gcode_preflight":SimpleNamespace(audit=audit)}
        exec(compile(module,str(source),"exec"),env)
        with self.assertRaisesRegex(ValueError,"Robin_nano_v2.0.3.c"):
            env["verificar_envio"]("G1 X1",{"perfil_cartesiano_confirmado":True,"mesa":[235,235,280]})
        audit.assert_not_called()
        with self.assertRaisesRegex(ValueError,"Robin_nano_v2.0.3.c"):
            env["_comando"]({"linha":"M104 S185"})
        conn.comando.assert_not_called()
        conn.comando.return_value=["ok"]
        self.assertEqual(env["_comando"]({"linha":"M503"}),{"resposta":["ok"]})
        conn.comando.assert_called_once_with("M503",4.0)


if __name__ == "__main__":
    unittest.main()
 for help]"]
        with patch.object(imp.SW,"Porta",return_value=fake):
            got=imp.sondar_porta({"porta":"COM_TEST"})
        self.assertTrue(got["firmware"].startswith("GRBL"))
        fake.escrever.assert_not_called()
        fake.fechar.assert_called_once()

    def test_connection_preserves_vendor_and_never_starts_real_thread(self):
        fake = Mock()
        fake.escrever.side_effect = lambda text:len(text.encode("ascii"))
        fake.ler_linhas.side_effect = [[], ROBIN]
        connection = imp.Conexao()
        with patch.object(imp.SW, "Porta", return_value=fake), patch.object(imp.threading,"Thread") as thread:
            try:
                info = connection.conectar("COM7",115200)
                self.assertEqual(info["firmware"],"Robin_nano_v2.0.3.c")
                self.assertEqual(info["firmware_familia"],"MKS Robin Nano")
                self.assertFalse(info["firmware_conflito"])
                self.assertEqual(info["firmware_capacidades"]["EMERGENCY_PARSER"],0)
                self.assertEqual(info["firmware_compatibilidade"],"nao_homologada")
                fake.escrever.assert_called_once_with("M115\n")
                thread.return_value.start.assert_called_once()  # mock only
            finally:
                connection.desconectar()


def vendor_info():
    return {"porta":"COM7", "mesa_configurada":[235,235,280], **imp.ler_m115(ROBIN)}
def fake_connection():
    conn=Mock()
    conn.info=vendor_info()
    conn.trab=None
    conn.situacao.return_value={"conectado":True,"imprimindo":False,"info":conn.info}
    return conn


class GuardTests(unittest.TestCase):
    def test_manual_only_exact_read_only_allowlist(self):
        info=vendor_info()
        for cmd in ("M115","m105"," M114 ","M119","M503"):
            self.assertTrue(setup.manual_command_allowed(info,cmd),cmd)
        for cmd in ("G28","G1 X1","M104 S200","M500","M502","M112","M115\nG1 X1","M503 S1","M105 M104"):
            self.assertFalse(setup.manual_command_allowed(info,cmd),cmd)

    def test_existing_marlin_and_virtual_still_authorized_by_existing_gate(self):
        self.assertTrue(setup.manual_command_allowed({"porta":"COM2","firmware":"Marlin"},"G1 X1"))
        self.assertTrue(setup.manual_command_allowed({"porta":"VIRTUAL"},"G1 X1"))

    def test_active_setup_guard_strict_despite_confirmed_profile(self):
        conn=fake_connection()
        base={"porta":"COM7","cartesiana":True,"confirmado":True,"mesa":[235,235,280],
              "homing_confirmado":True,"bico_livre":True}
        for action in ("movimento","extrusao"):
            with self.assertRaisesRegex(ValueError,"Robin_nano_v2.0.3.c"):
                setup.setup_action(conn,{**base,"acao":action,"eixo":"X"})
        conn.comando.assert_not_called()

    def test_readonly_setup_identify_remains_supported(self):
        conn=fake_connection()
        conn.comando.return_value=["ok"]
        self.assertIn("resposta",setup.setup_action(conn,{"porta":"COM7","acao":"identificar"}))
        self.assertEqual([c.args[0] for c in conn.comando.call_args_list],["M115","M105","M114"])

    def test_server_routes_fail_closed_without_importing_server(self):
        # Compile only the exact production functions; importing the server
        # would start unrelated databases / infrastructure. No physical device.
        source=Path(__file__).with_name("servidor.py")
        tree=ast.parse(source.read_text(encoding="utf-8"))
        wanted={"_comando","verificar_envio"}
        selected=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in wanted]
        self.assertEqual({node.name for node in selected},wanted)
        conn=fake_connection(); audit=Mock()
        module=ast.Module(body=selected,type_ignores=[])
        env={"CON":conn,"printer_setup":setup,"gcode_preflight":SimpleNamespace(audit=audit)}
        exec(compile(module,str(source),"exec"),env)
        with self.assertRaisesRegex(ValueError,"Robin_nano_v2.0.3.c"):
            env["verificar_envio"]("G1 X1",{"perfil_cartesiano_confirmado":True,"mesa":[235,235,280]})
        audit.assert_not_called()
        with self.assertRaisesRegex(ValueError,"Robin_nano_v2.0.3.c"):
            env["_comando"]({"linha":"M104 S185"})
        conn.comando.assert_not_called()
        conn.comando.return_value=["ok"]
        self.assertEqual(env["_comando"]({"linha":"M503"}),{"resposta":["ok"]})
        conn.comando.assert_called_once_with("M503",4.0)


if __name__ == "__main__":
    unittest.main()
