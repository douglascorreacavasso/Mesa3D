import json
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from printer_discovery import classify_pnp, deep_inventory, select_serial_target

class DiscoveryContract(unittest.TestCase):
    def setUp(self):
        self.ports = [{"porta":"COM3","nome":"CH340"}, {"porta":"COM7","nome":"other"}]

    def test_explicit_exact_port(self):
        self.assertEqual(select_serial_target({"porta":"com3","confirmado":True},self.ports),self.ports[0])

    def test_no_implicit_consent(self):
        for approval in (None,False,"true",1):
            with self.assertRaises(ValueError):
                select_serial_target({"porta":"COM3","confirmado":approval},self.ports)

    def test_no_broadcast_or_unknown_port(self):
        for port in ("", "COM8", "COM3,COM7", "VIRTUAL", "COM0"):
            with self.assertRaises(ValueError):
                select_serial_target({"porta":port,"confirmado":True},self.ports)

    def test_active_session_blocks_probe_or_reconnection(self):
        with self.assertRaises(ValueError):
            select_serial_target({"porta":"COM3","confirmado":True},self.ports,connected="COM7")

    def test_pnp_classification_dedup_no_raw_id(self):
        bridge={"Class":"USB","FriendlyName":"CH340","Status":"Error","InstanceId":r"USB\VID_1A86&PID_7523\PrivateSerial"}
        keyboard={"Class":"HID","FriendlyName":"Keyboard","Status":"OK","InstanceId":r"USB\VID_0000&PID_0000\ABC"}
        out=classify_pnp([bridge,bridge,keyboard])
        self.assertEqual(out,[{"nome":"CH340","classe":"USB","status":"Error","vid":"1A86","pid":"7523"}])
        self.assertNotIn("PrivateSerial",json.dumps(out))

    def test_pnp_ports_without_usb_device(self):
        self.assertEqual(classify_pnp({"Class":"Ports","FriendlyName":"COM1","InstanceId":"ACPI"}),[
            {"nome":"COM1","classe":"Ports","status":"Desconhecido","vid":"","pid":""}])

    def test_pnp_invalid_and_empty(self):
        self.assertEqual(classify_pnp([]),[])
        with self.assertRaises(ValueError):
            classify_pnp("invalid")

    def test_deep_windows_uses_mocked_pnp_only(self):
        run=Mock(return_value=SimpleNamespace(stdout="[]"))
        self.assertEqual(deep_inventory(platform="win32",run=run), {"suportado":True,"dispositivos":[]})
        argv=run.call_args.args[0]
        self.assertIn("Get-PnpDevice -PresentOnly",argv[-1])
        self.assertNotIn("M115",argv[-1])
        self.assertNotIn("Open",argv[-1])
        self.assertEqual(run.call_args.kwargs["timeout"],20)
        self.assertTrue(run.call_args.kwargs["check"])

    def test_unsupported_does_not_launch_process(self):
        run=Mock()
        self.assertFalse(deep_inventory(platform="linux",run=run)["suportado"])
        run.assert_not_called()

    def test_timeout_is_failure_not_empty(self):
        run=Mock(side_effect=subprocess.TimeoutExpired("mock",20))
        with self.assertRaisesRegex(RuntimeError,"20 s"):
            deep_inventory(platform="win32",run=run)

    def test_invalid_response_is_failure_not_empty(self):
        with self.assertRaises(RuntimeError):
            deep_inventory(platform="win32",run=Mock(return_value=SimpleNamespace(stdout="invalid json")))
