"""Offline-only error propagation through both UniXNU menu callers."""
import subprocess
from contextlib import ExitStack

from menu_probe import LIB, MENU_SHA, checked, marked, simulate
from early import FB, mark_source
from sources import section

MAIN = "2ef56f687d207b09a8fe1d67699f16581cb87166af8897b56d613d6458ec6290"
HEADER = "7acdc37f8c5540bf0df24797bb04ca09dc111414e75c72e8d2ee5f3843a34faf"


def once(src, old, new):
    assert src.count(old) == 1, old
    return src.replace(old, new)


def candidate(lib):
    menu = marked(checked(lib / "Menu.c", MENU_SHA))
    main = checked(lib / "Main.c", MAIN)
    header = checked(lib / "Internal.h", HEADER)
    # EntryCount is not an entry. Never use it to index Entries or Plugins.
    arm = "gBS->SetTimer (Timer, TimerPeriodic, EFI_TIMER_PERIOD_MILLISECONDS (TICK_MS));"
    menu = once(menu, "    return Config->DefaultIndex;\n  }\n\n  " + arm,
                "    return Count;\n  }\n\n  Status = " + arm + """
  if (EFI_ERROR (Status)) {
    gBS->CloseEvent (Timer);
    return Count;
  }""")
    menu = once(menu, "gBS->CloseEvent (Timer);\n  return Selected;",
                "gBS->CloseEvent (Timer);\n  return EFI_ERROR (Status) ? Count : Selected;")
    main = once(main, "    Entry  = &Config.Entries[Index];", """    if (Index >= Config.EntryCount) {
      return EFI_ABORTED;
    }
    Entry  = &Config.Entries[Index];""")
    old = "VOID\nUniXNUMenuRunTools ("
    new = "EFI_STATUS\nUniXNUMenuRunTools ("
    header = once(header, old, new)
    header = once(header, "return the chosen entry index.",
                  "return the chosen index, or EntryCount on event error.")
    menu = once(menu, old, new)
    # Preserve the existing no-plugins / Back paths and all cleanup.
    tools = section(menu, new, "BOOLEAN\nUniXNUMenuConfirm (")
    changed = once(tools, "  EFI_STATUS                   Status;",
                   "  EFI_STATUS                   Status;\n  EFI_STATUS                   Result = EFI_SUCCESS;")
    changed = once(changed, "    return;", "    return EFI_SUCCESS;")
    changed = once(changed, "    if ((Selected == 0) || (Selected > PluginCount)) {", """    if (Selected >= Tools.EntryCount) {
      Result = EFI_ABORTED;
      break;
    }
    if (Selected == 0) {""")
    changed = once(changed, "    FreePool (Handles);\n  }\n}",
                   "    FreePool (Handles);\n  }\n  return Result;\n}")
    menu = once(menu, tools, changed)
    main = once(main, "      UniXNUMenuRunTools (&Ui, &Config);", """      Status = UniXNUMenuRunTools (&Ui, &Config);
      if (EFI_ERROR (Status)) {
        return Status;
      }""")
    return {"Menu.c": menu, "Main.c": main, "Internal.h": header}


def check(lib, out, execute):
    # A dedicated negative control must terminate at wait_event, not return
    # an EFI error. Don't accept an arbitrary timeout or assertion failure.
    out.mkdir()
    try:
        simulate(lib, out, execute, strict=2)
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 86 or exc.cmd != [str(out / "menu-host")]:
            raise
    else:
        raise AssertionError("upstream unarmed wait not reproduced")
    src = candidate(lib)
    main = section(src["Main.c"], "    if (Index >= Config.EntryCount)", "    Entry  =")
    tools = section(src["Menu.c"], "    if (Selected >= Tools.EntryCount)", "    if (Selected == 0)")
    (out / "guards.inc").write_text("""
static int main_guard(UNIXNU_CONFIG Config,UINTN Index){
""" + main + """
  return EFI_SUCCESS;
}
static int tools_guard(UNIXNU_CONFIG Tools,UINTN Selected){
  EFI_STATUS Result=EFI_SUCCESS;
  do {
""" + tools + """
  } while(0);
  return Result;
}
""")
    simulate(lib, out, execute, strict=1, guarded=src["Menu.c"])
    return "Upstream unarmed wait trapped; 54 guarded cases / both index guards", dict(
        cases=54, upstream_wait_trap=86, hardware=False, real_time=False)


def build_guarded(ws, build, reset, previous, transform=candidate, profile="menu-guard"):
    lib = ws.parent / LIB
    edits = {lib / name: text for name, text in transform(lib).items()}
    edits[ws / FB] = mark_source((ws / FB).read_bytes())
    with ExitStack() as stack:
        for path, text in edits.items():
            stack.callback(path.write_bytes, path.read_bytes())
            path.write_text(text)
        _, data = build(profile, reset)
    ref, cur = previous["details"]["audit"], data["audit"]
    assert ref["apriori"] == cur["apriori"], "timer/probe/SimpleFb drift"
    assert ref["apriori_sha256"] == cur["apriori_sha256"], "full APRIORI drift"
    assert ref["menu_pe"] != cur["menu_pe"], "missing guard variant"
    return "UniXNU PE changed; APRIORI + 3 control PEs match / " + cur["fd_sha256"][:12], data
