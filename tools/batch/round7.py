"""Offline only. Keep the R6 event loop as an unchanged control."""
from pathlib import Path
from menu_guard import candidate, once, build_guarded
from menu_probe import HERE, section, checked, UI_SHA


def polling(lib):
    files = candidate(lib)
    src = once(files["Menu.c"], "UINTN\nUniXNUMenuRun (",
               (HERE/"poll.inc").read_text()+"\nUINTN\nUniXNUMenuRun (")
    files["Menu.c"] = once(src, "gBS->WaitForEvent (EventCount, Events, &Signaled)",
                           "CaihongPoll (EventCount, Events, &Signaled)")
    return files


def simulate(lib, out, execute):
    out.mkdir()
    ui = checked(lib/"Ui.c", UI_SHA)
    src = polling(lib)["Menu.c"]
    (out/"types.inc").write_text((HERE/"test_early.c").read_text().split("static int calls,")[0])
    (out/"fill.inc").write_text(section(ui,"STATIC\nVOID\nFillRect (","//\n// Draw Text"))
    (out/"loop.inc").write_text(section(src,"#define TICK_MS","#ifndef SCAN_SUSPEND")+
        section(src,"STATIC\nEFI_STATUS\nCaihongMenuMark (","//\n// The Tools submenu"))
    host = (HERE/"menu_host.c").read_text().split("int main(void)")[0]
    host = once(host, "static struct {\n  __typeof__(&create)", """#include "poll_host.inc"
static struct {
  __typeof__(&check_event) CheckEvent;
  __typeof__(&delay) Stall;
  __typeof__(&create)""")
    host = once(host, "bs={create,", "bs={check_event,delay,create,")
    (out/"host.c").write_text(host+'#include "poll_main.inc"\n')
    exe = out/"poll"
    execute(["gcc","-Wall","-Werror","-Wno-unused-but-set-variable","-O2","-I",str(HERE),
             str(out/"host.c"),"-o",str(exe)])
    assert execute([str(exe)],capture=True,timeout=10).strip()=="poll 54"
    return "54 host cases / silence, late loss, keys, errors, last poll", dict(
        polls_per_wait=200,stall_us=5000,wall_clock_verified=False,service_hang_covered=False)


def signals(ws, lib):
    from profiles import PROBE, CASES
    from menu_probe import MENU_SHA
    probe = (ws/PROBE).read_text()
    assert "gBS->SetTimer (mDeadline, TimerRelative," in probe
    assert "gBS->SetTimer (Timer, TimerPeriodic," in checked(lib/"Menu.c", MENU_SHA)
    assert CASES["reset"][:3] == (1,0,0)
    return "Menu + reset share EFI timer service / no independent progress proof", dict(
        independent_event_delivery_verified=False, hardware_watchdog_in_reset=False,
        reset_identifies_stage=False, stall_clock_independence_unknown=True)


def chain(results, names):
    rows = {k: results[k]["details"]["audit"]["chain"] for k in names}
    assert len(rows)==10
    for key in ("sec","core","initrd","darwin"):
        assert len({rows[k][key] for k in ("menu-marker","menu-guard","menu-poll")})==1,key
    return "10 FVs / SEC, DXE Core, PadInitrd, Darwin stable across 3 menu builds", rows


def limits(results):
    m=results["generated ADT"]["details"]
    d=results["UFS rejection"]["details"]
    assert m["span_MiB"]-sum(m["excluded_MiB"])==m["usable_MiB"]==5974
    assert m["low_candidate_bytes"]==113377280 and not m["xnu_adoption_verified"]
    block=4096
    assert d["existing_arch_occupies_userdata"] and not d["direct_ufs_eligible"]
    assert d["minimum_B"]>d["internal_gap_blocks"]*block
    assert d["board_last"]>d["data_last"]>d["disk_last"]
    delta=(d["data_last"]-d["disk_last"])*block
    return f"5974 MiB host only / data endpoint exceeds disk by {delta} B",dict(
        endpoint_excess_B=delta,minimum_B=d["minimum_B"],
        largest_internal_gap_B=d["internal_gap_blocks"]*block,
        extra_low_memory_adopted=None,xnu_started=False,storage_ready=False)
