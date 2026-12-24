"""Cross-check the 8 GB overlay, exercise real C callbacks with mock services."""
import hashlib
import json
import re
import subprocess
import tomllib
from pathlib import Path

from profiles import PROBE, PIN
from sources import ROOT, STAGE, script, section

PKG = Path("Platforms/OnePlus/caihongPkg")
FB = Path("Silicon/Silicium/SiliciumPkg/Drivers/SimpleFbDxe/SimpleFb.c")
EVIDENCE = ROOT / "docs/evidence/inputs.json"
SIMPLE_HASH = "926136fbf45aef45fda9a18c797e21cc361c2dbe34003176eadf9e98034a05d6"
OMIT = {"PadRam06","PadRam07","PadRam12"}


def span(pair):
    a,n = (int(x,16) for x in pair)
    return a,a+n


def overlap(r,s):
    return max(0,min(r[1],s[1])-max(r[0],s[0]))


def read_map(path):
    src = path.read_text().split("// Other Memory Regions")[0]
    pairs = re.findall(r'"(\w+)"\s*,\s*(0x\w+),\s*(0x\w+)',src)
    table = {k:span((a,n)) for k,a,n in pairs}
    assert len(table)==len(pairs), "duplicate memory descriptor"
    return table


def memory(table):
    data=json.loads(EVIDENCE.read_text())
    orig={k:span(pair) for k,pair in data["ddr"].items()}
    assert table=={k:v for k,v in orig.items() if k not in OMIT}, "overlay vs archived ranges"
    ram=sorted(map(span,data["arch_ram"]))
    fixed=list(map(span,data["arch_fixed"]))
    cma=span(data["arch_cma"])
    for spans in (ram,sorted(table.values())):
        assert all(x[0]<x[1] for x in spans)
        assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:])), "overlap"
    def issues(t):
        bad={}
        for k,r in t.items():
            if not (k.startswith("PadRam") or k in (
                "DXE_Heap","SEC_Heap","Sched_Heap","Kernel","UEFI_Stack","UEFI_FD",
                "MMU_PageTables","FV_Region","Display_Reserved","Log_Buffer","Info_Blk")):
                continue
            if (sum(overlap(r,x) for x in ram)!=r[1]-r[0] or
                    any(overlap(r,x) for x in fixed+[cma])):
                bad[k]=r
        return bad
    assert set(issues(orig))==OMIT and not issues(table)
    for key in OMIT:
        assert set(issues({**table,key:orig[key]}))=={key}, key
    start,end=table["Display_Reserved"]
    assert end-start==43*(1<<20)
    assert table["Kernel"][0]<=0xb6fff000<0xb7fff000<=table["Kernel"][1]
    return {"ddr_entries":len(table),"excluded":sorted(OMIT),
            "checked_ranges":sum(k.startswith("PadRam") for k in table)+11,
            "observed_arch_initrd_inside_Kernel":True,"live_efi_map":False}


def callbacks(probe,fb,dsc,table,tmp,execute):
    assert hashlib.sha256(probe).hexdigest()==PIN
    assert hashlib.sha256(fb).hexdigest()==SIMPLE_HASH
    params=dict(re.findall(r'\.(PcdFrameBuffer\w+)\|(\d+)',dsc))
    assert len(params)==3
    defines="".join(f"#define {k} {v}\n" for k,v in params.items())
    defines+=f'#define DISPLAY_BASE {table["Display_Reserved"][0]}ULL\n'
    # Run the baseline branch only. No hardware service implementations.
    stripped=re.sub(r"(?m)^#include .*","",probe.decode())
    plain=execute(["cpp","-P","-undef","-"],stdin=stripped,capture=True)
    functions="".join(section(fb.decode(),"EFI_STATUS\n"+f+" (","\nEFI_STATUS\n")
                      for f in ("GetFrameBufferInfos","SetFrameBufferModeDetails"))
    (tmp/"geometry.inc").write_text(defines)
    (tmp/"reviewed.inc").write_text(functions+plain)
    binary=tmp/"dxe-host"
    execute(["gcc","-std=gnu11","-O1","-fno-strict-aliasing","-Werror=implicit-function-declaration",
             "-I",str(tmp),str(Path(__file__).with_name("dxe_host.c")),"-o",str(binary)])
    msg=execute([str(binary)],capture=True).strip()
    return msg,dict(scenarios=10,deadline_s=90,gop_pitch_B=12000,gop_bytes=25440000,
                    source_sha256=[PIN,SIMPLE_HASH],hardware=False,actual_scanout_unknown=True)


def menu(unixnu):
    body=script(STAGE)
    timeout,=re.findall(r"menu_timeout_sec:.*?default: '(\d+)'",
                        (ROOT/".github/workflows/caihong-8gb-stage1-bootimg.yml").read_text(),re.S)
    raw=section(body,"[boot]\n","\nEOF").replace("${MENU_TIMEOUT_SEC}",timeout)
    config=tomllib.loads(raw)
    entry,=[e for e in config["entry"] if e["id"]==config["boot"]["default"]]
    assert entry["type"]=="action" and entry["action"]=="reset"
    assert config["boot"]["timeout"]==config["boot"]["fallback_timeout"]==60
    lib=unixnu/"package/UniXNUPkg/Library/UniXNULib"
    action=section((lib/"Boot.c").read_text(),"case UniXNUActionReset:","break;")
    assert "gRT->ResetSystem (EfiResetCold" in action
    text=(lib/"Menu.c").read_text()
    assert "RemainingMs = Config->Timeout * 1000;" in text
    assert "Selected = Config->DefaultIndex;" in text.split("menu: timeout, booting default %u",1)[1]
    return "Default menu action = cold reset at 60 s if reached",dict(
        default_s=60,action="reset",actual_session_verified=False)
