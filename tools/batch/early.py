"""Inspect the historical Arch DTB and isolate the pre-menu SimpleFb marker."""
import hashlib
import re
import tomllib
from pathlib import Path

import yaml
from diagnostics import FB, SIMPLE_HASH
from profiles import PROBE
from sources import STAGE, WORKFLOWS, script, section

HERE = Path(__file__).parent
ARCH = "11a3256ac5846bc0c8cbf7be4c49b7e49dd31805f90ac655d8a8550b052c8aa8"
DTB = "0938ffec2c5b871dbc80515a05cdbad36a7644e58ac58a8876b31972eb61076f"


def check_tree(root, execute):
    body = script(STAGE)
    workflow = yaml.safe_load((WORKFLOWS/f"caihong-{STAGE}.yml").read_bytes())
    url = workflow[True]["workflow_dispatch"]["inputs"]["dtb_source_url"]["default"]
    img, dtb = root/"arch-input.img", root/"stage.dtb"
    execute(["curl","--proto","=https","--proto-redir","=https","-fsSL","--retry","2",
             "--max-time","100","--max-filesize","46206976","-o",str(img),url])
    assert hashlib.sha256(img.read_bytes()).hexdigest()==ARCH
    code = section(body,"import hashlib, struct, sys\nfrom pathlib import Path\n\nsrc = Path(sys.argv[1])","\nPY")
    execute(["python3","-I","-",str(img),str(dtb)],stdin=code)
    img.unlink()
    assert hashlib.sha256(dtb.read_bytes()).hexdigest()==DTB
    tree = execute(["dtc","-q","-I","dtb","-O","dts",str(dtb)],capture=True)
    assert "oneplus,caihong" in tree and "qcom,sm8650" in tree
    # Inspect the entire DTB before ABL fixups. Never publish the DT or command line.
    hints = dict(simplefb="simple-framebuffer" in tree,
                 splash_node=bool(re.search(r"(?m)^\s*splash_region(?:@\w+)?\s*\{",tree)),
                 splash_text="splash" in tree.lower(), base_token="0xd5100000" in tree.lower(),
                 panel="csot,ppc100hb1-1" in tree)
    return " ".join(f"{k}={int(v)}" for k,v in hints.items()),dict(**hints,dtb=DTB,arch=ARCH)


def mark_source(raw):
    assert hashlib.sha256(raw).hexdigest()==SIMPLE_HASH
    src = raw.decode()
    head = "EFI_STATUS\nEFIAPI\nRegisterFrameBuffer ("
    tail = "  return EFI_SUCCESS;\n\ncleanup:"
    assert src.count(head)==src.count(tail)==1
    assert src.index(head)<src.index("Status = gBS->InstallMultipleProtocolInterfaces")<src.index(tail)
    src=src.replace(head,(HERE/"early_gop.inc").read_text()+"\n"+head)
    return src.replace(tail,"  (VOID)CaihongEarlyMark (&mFrameBuffer, Status);\n"+tail)


def check_mark(root, execute):
    exe=root/"gop-host"
    execute(["gcc","-O2","-Wall","-Werror",str(HERE/"test_early.c"),"-o",str(exe)])
    return execute([str(exe)],capture=True).strip(),dict(hardware=False)


def reach(ws):
    code=(ws/PROBE).read_text()
    loader=(ws/"BoardDarwinBoot/DarwinBootPkg/Driver/DarwinBoot.c").read_text()
    assert code.count("RunPanelPattern ();")==1
    assert "RunPanelPattern ();" in section(code,"PrepareWatchedHandoff (VOID)","STATIC PAD_HANDOFF_WATCHDOG_PROTOCOL")
    assert "Watchdog->Prepare ();" in loader
    menu=tomllib.loads(section(script(STAGE),"[boot]\n","\nEOF").replace("${MENU_TIMEOUT_SEC}","60"))
    assert [(e["type"],e["action"]) for e in menu["entry"]]==[("action","reset"),("action","tools")]
    return "Historical menu has no kernel entry; alpha call is in watched handoff",dict(menu_action_only=True)


def build_mark(ws, build, reset, baseline):
    path=ws/FB
    original=path.read_bytes()
    try:
        path.write_text(mark_source(original))
        _,data=build("early-gop",reset)
    finally:
        path.write_bytes(original)
    ref=baseline["details"]["audit"]["apriori"]
    now=data["audit"]["apriori"]
    assert ref["simplefb"]["pe_sha256"] != now["simplefb"]["pe_sha256"], "missing variant"
    assert all(ref[k]==now[k] for k in ("timer","probe")), "control drift"
    return "SimpleFb changed; timer + reset probe match / "+data["audit"]["fd_sha256"][:12],data
