"""Compare the pre-menu marker with a separately marked menu in isolated builds."""
import hashlib
from pathlib import Path
from early import HERE, FB, mark_source
from sources import ROOT, section

MENU_SHA = "55584eaae32fab3c25afe390c785310f7769512a17d5b84c7b7be43d3d50ec5b"
UI_SHA = "7f5a2773424a5a8cc68c12d061744ffd80c2847aa6595625740f41e0b5ea6792"
LIB = Path("unixnu/package/UniXNUPkg/Library/UniXNULib")


def checked(path, sha):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==sha, path.name
    return raw.decode()


def marked(code):
    start="UINTN\nUniXNUMenuRun ("
    hit='  UniXNULog (\n    "menu: shown'
    assert code.count(start)==code.count(hit)==1
    helper=(HERE/"early_gop.inc").read_text()
    old="900 + Index * 400, 920, 400, 280"
    assert helper.count(old)==1
    helper=helper.replace("CaihongEarlyMark","CaihongMenuMark").replace(old,"48 + Index * 112, 48, 112, 64")
    call="""  if (Ui->Mode == UniXNUUiGraphics) {
    (VOID)CaihongMenuMark (Ui->Gop, EFI_SUCCESS);
  }
"""
    return code.replace(start,helper+"\n"+start).replace(hit,call+hit)


def simulate(lib,out,execute,strict=0,guarded=None):
    code=checked(lib/"Menu.c",MENU_SHA)
    ui=checked(lib/"Ui.c",UI_SHA)
    fill="FillRect (Ui, 0, 0, Ui->Width, Ui->Height, mBackground);"
    assert ui.count(fill)==2 and fill in section(ui,"VOID\nDrawFramePortrait (","DrawStatusPortrait (")
    assert fill in ui[ui.index("UniXNUUiDrawFrame ("):]
    (out/"types.inc").write_text((HERE/"test_early.c").read_text().split("static int calls,")[0])
    (out/"fill.inc").write_text(section(ui,"STATIC\nVOID\nFillRect (","//\n// Draw Text"))
    defs=section(code,"#define TICK_MS","#ifndef SCAN_SUSPEND")
    variants = [(1,guarded)] if guarded else enumerate((code,marked(code)))
    for variant,src in variants:
        start="STATIC\nEFI_STATUS\nCaihongMenuMark (" if variant else "UINTN\nUniXNUMenuRun ("
        loop=section(src,start,"//\n// The Tools submenu")
        (out/"loop.inc").write_text(defs+loop)
        exe=out/"menu-host"
        execute(["gcc","-O2","-Wall","-Werror","-Wno-unused-but-set-variable",f"-DMARKED={variant}",f"-DSTRICT={strict}",
                 "-I",str(out),"-I",str(HERE),str(HERE/"menu_host.c"),"-o",str(exe)])
        expected = 54 if guarded else 48
        assert execute([str(exe)],capture=True,timeout=10).strip()==f"menu variant={variant} cases={expected}"
    if strict:
        return
    return "96 cases / graphics clear erases center / 12 and 36 s headless mock",dict(
        cases=96,timeout_seconds=[12,36],actual_elapsed_time=False,hardware=False)


def registration(ws,execute):
    execute(["python3","-I","-B",str(ROOT/"tests/check_gop_registration.py"),str(ws/FB)])
    return "6 mocked registration paths",dict(cases=6)


def new_build(ws,build,reset,previous):
    menu=ws.parent/LIB/"Menu.c"
    fb=ws/FB
    raw=fb.read_bytes()
    src=checked(menu,MENU_SHA)
    try:
        menu.write_text(marked(src))
        fb.write_text(mark_source(raw))
        _,data=build("menu-marker",reset)
    finally:
        fb.write_bytes(raw)
        menu.write_text(src)
    ref=previous["details"]["audit"]
    cur=data["audit"]
    assert ref["apriori"]==cur["apriori"], "Timer, probe or SimpleFb drift"
    assert ref["menu_pe"]!=cur["menu_pe"], "UniXNU marker missing"
    return "UniXNU PE changed; timer + probe + SimpleFb unchanged / "+cur["fd_sha256"][:12],data


def usb(results,names):
    rows={k:results[k]["details"]["audit"]["usb"] for k in names}
    assert all(not x["export_driver"] for x in rows.values())
    count=sum(x["guid_files"] for x in rows.values())
    return f"{len(rows)} FVs / no PadUsbLogDxe / USB device protocol GUID hits {count}", rows
