import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import setup_vi as wizard


class SetupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        (self.home / "LarryFriend-unsigned.apk").write_bytes(b"mock")
        for target, value in (("ROOT",self.home),("tool",lambda name:name)):
            p = patch.object(wizard,target,value)
            p.start()
            self.addCleanup(p.stop)
        for name in ("run","yes","input","print"):
            p = patch.object(wizard,name,create=True)
            setattr(self,name,p.start())
            self.addCleanup(p.stop)

    def test_refusal(self):
        self.yes.return_value = False
        wizard.certificate(self.home)
        wizard.sign(self.home)
        wizard.usb()
        self.run.assert_not_called()

    def test_no_overwrite(self):
        (self.home/"server.key").touch()
        with self.assertRaises(ValueError):
            wizard.certificate(self.home)
        self.run.assert_not_called()

    def test_sign_order(self):
        self.yes.return_value = True
        wizard.sign(self.home)
        self.assertEqual([c.args[:2] for c in self.run.call_args_list],
                         [("keytool","-genkeypair"),("apksigner","sign"),("apksigner","verify")])

    def test_local_start(self):
        for f in ("server.crt","server.key"):
            (self.home/f).touch()
        self.input.side_effect = ["An","", "notes.txt"]
        self.yes.return_value = True
        wizard.start(self.home)
        self.assertEqual(self.run.call_args.args[1:],("-B","server.py","--owner=An","--source=notes.txt"))

    def test_usb(self):
        self.yes.return_value = True
        wizard.usb()
        wizard.usb(True)
        self.assertEqual(self.run.call_args_list[0].args,("adb","-d","reverse","tcp:18763","tcp:18763"))
        self.assertEqual(self.run.call_args.args,("adb","-d","reverse","--remove","tcp:18763"))
