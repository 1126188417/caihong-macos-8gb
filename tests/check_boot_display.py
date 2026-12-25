"""Synthetic sysfs tests. No device needed."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

spec=importlib.util.spec_from_file_location("display", Path(__file__).resolve().parents[1]/"tools/check_boot_display.py")
display=importlib.util.module_from_spec(spec)
spec.loader.exec_module(display)


def num(n):
    return n.to_bytes(4,"big")


class Display(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.dt=self.root/"firmware/devicetree/base"
        self.fb=self.dt/"chosen/framebuffer@0"
        self.fb.mkdir(parents=True)
        (self.dt/"compatible").write_bytes(b"oneplus,caihong\0qcom,sm8650\0")
        (self.dt/"#address-cells").write_bytes(num(2))
        (self.dt/"#size-cells").write_bytes(num(2))
        (self.fb/"compatible").write_bytes(b"simple-framebuffer\0")
        (self.fb/"reg").write_bytes(num(0)+num(display.BASE)+num(0)+num(25440000))
        for k,n in [("width",3000),("height",2120),("stride",12000)]:
            (self.fb/k).write_bytes(num(n))
        (self.fb/"format").write_bytes(b"x8r8g8b8\0")

    def row(self):
        return display.collect(self.root)["simplefb"][0]

    def test_separate_current(self):
        fb=self.root/"class/graphics/fb0"
        fb.mkdir(parents=True)
        (fb/"stride").write_bytes(b"12032\n")
        self.assertEqual(display.collect(self.root)["current_fb0"]["stride"],12032)
        self.assertEqual(self.row()["stride"],12000)
        self.assertTrue(self.row()["rows_fit"])
        self.assertEqual(self.row()["offset_B"],0)

    def test_disabled_and_long_rows(self):
        (self.fb/"status").write_bytes(b"disabled\0")
        (self.fb/"stride").write_bytes(num(12032))
        self.assertFalse(self.row()["enabled"])
        self.assertFalse(self.row()["rows_fit"])

    def test_unknown_and_unsupported(self):
        (self.fb/"reg").write_bytes(num(1))
        self.assertEqual(self.row()["range"],"unknown")
        (self.fb/"compatible").unlink()
        self.assertEqual(display.collect(self.root)["simplefb"],[])

    def test_memory_region(self):
        p=self.dt/"reserved-memory"
        bank=p/"bank"
        bank.mkdir(parents=True)
        (p/"#address-cells").write_bytes(num(1))
        (p/"#size-cells").write_bytes(num(1))
        (bank/"phandle").write_bytes(num(3))
        (bank/"reg").write_bytes(num(display.BASE)+num(43<<20))
        (self.fb/"memory-region").write_bytes(num(3))
        self.assertTrue(self.row()["conflicting_descriptions"])
        (self.fb/"reg").unlink()
        self.assertEqual(self.row()["region_B"],43<<20)
        (p/"ranges").write_bytes(num(3))
        self.assertEqual(self.row()["range"],"unknown")

    def test_unrelated_device(self):
        (self.dt/"compatible").write_bytes(b"other\0")
        with self.assertRaises(ValueError): display.collect(self.root)


if __name__=="__main__":
    unittest.main()
