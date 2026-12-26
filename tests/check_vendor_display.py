"""Run locally with dtc + fdtoverlay. Synthetic boot container, no tablet input."""
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import vendor_display as v


def dt(source):
    return subprocess.run(["dtc","-q","-I","dts","-O","dtb"],input=source.encode(),
                          stdout=subprocess.PIPE,check=True).stdout


def test():
    base=dt("""/dts-v1/; / {
        qcom,msm-id=<577 131072>;
        #address-cells=<2>; #size-cells=<2>;
        chosen { bootargs="PRIVATE"; };
        reserved-memory {
            #address-cells=<2>; #size-cells=<2>; ranges;
            splash@d5100000 { reg=<0 0xd5100000 0 0x2b00000>; phandle=<1>; };
        };
        framebuffer { compatible="simple-framebuffer"; memory-region=<1>;
            width=<3000>; height=<2120>; stride=<12000>; format="x8r8g8b8";
        };
    };""")
    overlay=dt("""/dts-v1/; /plugin/; / { qcom,msm-id=<577 131072>;
        fragment@0 { target-path="/framebuffer"; __overlay__ { stride=<12032>; }; };
    };""")
    v.TOOL=shutil.which("fdtoverlay") or v.TOOL
    table=bytearray(24*v.M)
    pos=32+16*32
    struct.pack_into(">8I",table,0,0xd7b7ab1e,pos+len(overlay),32,32,16,32,4096,0)
    for i in v.IDS:
        struct.pack_into(">II",table,32+i*32,len(overlay),pos)
    table[pos:pos+len(overlay)]=overlay
    image=bytearray(4096)
    struct.pack_into("<8sII",image,0,b"VNDRBOOT",4,4096)
    struct.pack_into("<I",image,2100,len(base)*6)
    v.VENDOR_PIN=hashlib.sha256(base*6).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"mock.zip"
        with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("vendor_boot_a.img",image+base*6)
            z.writestr("dtbo_a.img",table)
        try:
            v.backup(path,"0"*64)
        except ValueError:
            pass
        else:
            raise AssertionError("bad hash accepted")
        r=v.backup(path,hashlib.sha256(path.read_bytes()).hexdigest())
    assert not r["failed"] and not r["actual_selection_known"] and "PRIVATE" not in str(r)
    assert r["base4"]["display"][0]["referenced"]
    assert r["base4"]["display"][0]["ranges"]==[["0xd5100000",0x2b00000]]
    assert r["base4"]["display"][1]["stride"]==12000
    g,=r["overlays"]
    assert g["ids"]==list(v.IDS) and g["summary"]["display"][1]["stride"]==12032
    print("PASS mock vendor ZIP, wrong hash, reserved memory, 4 overlays and privacy")

if __name__=="__main__":
    test()
