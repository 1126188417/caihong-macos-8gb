"""Run independent checks to completion. Never package or export firmware."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from threading import local
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import diagnostics as diag
import combined
import early
import menu_probe
import evidence
import menu_guard
import round18
import round17
import round16
import round15
import round14
import round7
import round8
import round9
import mu_route
import ram_review
import lifetime_tests
import initrd_replay
import trace_test
from profiles import CASES, PROBE, LOADER, flags, guard, validate
from sources import PINS, STAGE, ROOT, simulation, stage_scripts, script, section

REPORT = ROOT / "batch-report.json"
results = {}
worker = local()


def publish():
    data = dict(commit=os.getenv("GITHUB_SHA"), inputs=PINS, results=results,
                hardware_tested=False, android_image_built=False, xnu_built=False)
    REPORT.write_text(json.dumps(data, indent=2) + "\n")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        lines = ["## Caihong 8GB · offline batch", "",
                 "No device test, Android image, XNU or macOS build.", "",
                 "|Check|Result|Seconds|Evidence or first error|", "|---|---|---:|---|"]
        for key, row in results.items():
            note = html.escape(row["note"]).replace("|", "&#124;").replace(chr(96), "'")
            lines.append(f"|{key}|{row['status']}|{row['seconds']}|<code>{note}</code>|")
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text("\n".join(lines) + "\n")


def evaluate(name, action, *deps):
    diagnostics = []
    blocked = [key for key in deps if results[key]["status"] != "PASS"]
    start = time.monotonic()
    with tempfile.TemporaryFile(mode="w+") as log:
        worker.log = log
        try:
            if blocked:
                row = dict(status="SKIP", note="Requires " + ", ".join(blocked))
            else:
                note, details = action()
                row = dict(status="PASS", note=note, details=details)
        except Exception as exc:
            log.seek(0)
            lines = log.read().splitlines()
            errors = [s for s in lines if re.search(
                r"(?i)fatal:|error:|error [0-9a-f]{4}:|undefined symbol|no such file|not found", s)]
            for line in list(dict.fromkeys(errors[:10] + lines[-18:])):
                diagnostics.append("  " + line[:420])
            msg = (errors or lines[-1:] or [str(exc)])[0] if isinstance(
                exc, subprocess.CalledProcessError) else str(exc)
            row = dict(status="FAIL", note=(msg or type(exc).__name__)[:240])
    row["seconds"] = round(time.monotonic() - start, 1)
    return name, row, diagnostics


def record(name, row, diagnostics):
    print(f"::group::{name}", flush=True)
    for line in diagnostics:
        print(line)
    results[name] = row
    print(name, row["status"], row["note"], flush=True)
    print("::endgroup::", flush=True)
    publish()


def run_step(*args):
    record(*evaluate(*args))


def parallel(steps):
    # Independent siblings only. Never publish reports from worker threads.
    with ThreadPoolExecutor(max_workers=3) as pool:
        pending = [pool.submit(evaluate, *args) for args in steps]
        for future in pending:
            record(*future.result())


def batch(root):
    ws = root / "mu"
    out = root / "checks"
    out.mkdir()
    env = dict(os.environ, root=str(root), out_dir=str(out),
               GITHUB_STEP_SUMMARY=str(root / "internal.md"),
               CLANG_BIN="/usr/lib/llvm-18/bin/", PATH="/usr/lib/llvm-18/bin/:" + os.environ["PATH"])
    sources = {}
    builds = set()

    def execute(argv, cwd=root, stdin=None, capture=False, timeout=None):
        return subprocess.run(argv, cwd=cwd, env=env, input=stdin, text=True, check=True,
                              stdout=subprocess.PIPE if capture else worker.log,
                              stderr=worker.log, timeout=timeout).stdout

    def setup():
        code = section(script("v21"), "/usr/bin/python3 -m venv env", "cat > probe.s")
        execute(["bash", "-euc", code])
        return "Shared Unicorn 2.1.4", {}

    def simulate(key):
        sub = root / key
        sub.mkdir()
        (sub / "env").symlink_to(root / "env", target_is_directory=True)
        execute(["bash", "-c", simulation(key)], sub)
        report = json.loads((sub / "summary.json").read_text())
        return "Synthetic ARM64 only", report

    def archive():
        execute([sys.executable, "-I", "-B", str(ROOT / "tests/check_archive.py")])
        return "H6 memory, display and storage arithmetic", {}

    run_step("archive", archive)
    run_step("Unicorn", setup)
    parallel([(key, lambda key=key: simulate(key), "Unicorn") for key in PINS if key != STAGE])

    def stage():
        sources["scripts"], sources["env"], sources["inspect"] = stage_scripts()
        return "Pinned workflow, Python and Bash parsed", {}

    def prepare(key):
        execute(["bash", "-c", sources["scripts"][key]])
        return {"fetch": "Source pins checked", "overlay": "8GB Stage 1 memory map",
                "bounded": "16,044 synthetic cases + negative controls",
                "tools": "Shared BaseTools", "shim": "BootShim assembled"}[key], {}

    def probe():
        raw = (ws / PROBE).read_bytes()
        sources["patched"] = validate(raw)
        return "5 probe profiles + 3 invalid combinations", {}

    run_step("syntax", stage)
    for key, dep in [("fetch","syntax"), ("overlay","fetch"), ("bounded","overlay"),
                     ("tools","fetch"), ("shim","overlay")]:
        run_step(key, lambda: prepare(key), dep)
    run_step("probe preflight", probe, "overlay")

    def ranges():
        return diag.read_map(ws / diag.PKG / "Library/MemoryMapLib/MemoryMapLib.c")

    def host():
        return diag.callbacks((ws / PROBE).read_bytes(), (ws / diag.FB).read_bytes(),
                              (ws / diag.PKG / "caihong.dsc").read_text(), ranges(), out, execute)

    run_step("DDR vs Arch", lambda: ("50 entries, 21 ranges and 3 negative controls",
                                    diag.memory(ranges())), "overlay")
    run_step("DXE host", host, "overlay")
    run_step("menu reset", lambda: diag.menu(root / "unixnu"), "fetch")

    run_step("upstream", lambda: combined.upstream(execute,sources["scripts"]["fetch"]), "syntax")
    run_step("shared DTS", lambda: combined.common(execute,sources["scripts"]["fetch"]), "syntax")
    run_step("source diff", lambda: combined.compare(root,execute), "fetch","upstream")
    run_step("UFS rejection", lambda: combined.storage(root), "fetch","upstream")
    run_step("scanout", lambda: combined.display(root,execute), "fetch","upstream")
    run_step("generated ADT", lambda: combined.window(root,execute,sources["scripts"]["bounded"]),
             "bounded","upstream","shared DTS")

    run_step("historical DTB", lambda: early.check_tree(root,execute), "syntax")
    run_step("GOP mock", lambda: early.check_mark(root,execute))
    run_step("menu path", lambda: early.reach(ws), "bounded")

    def shim_diff():
        folder = ROOT / "tools/batch"
        def assemble(name):
            obj = out / (name+".o")
            raw = out / (name+".bin")
            execute(["clang-18","--target=aarch64-none-elf","-c",str(folder/(name+".s")),"-o",str(obj)])
            execute(["llvm-objcopy-18","-O","binary","-j",".text",str(obj),str(raw)])
            return str(raw)
        report = json.loads(execute([str(root/"env/bin/python"),"-I","-B",str(folder/"shim_diff.py"),
            str(out/"offline-shim.bin"), assemble("shim_guard"), str(root/"stage.dtb"),
            assemble("shim_partial")], capture=True, timeout=120))
        ok = list(report["cases"].values()).count(8)
        assert report["control_bytes_before_hook"] == 32848
        return f"Original stopped before store 2054 / {ok} copies / {len(report['cases'])-ok} zero-write refusals",report

    def entry13(mode):
        report = json.loads(execute([str(root/'env/bin/python'), '-I', '-B',
            str(ROOT/'tools/batch/entry13.py'), mode, str(root/'stage.dtb'),
            str(root/'v18/probe.bin')], capture=True, timeout=60))
        return f"{len(report['cases'])} host cases / no device", report

    def copy_fixtures():
        script_path = ROOT/'tools/batch/windows/Verify-Copies.ps1'
        result = execute(['pwsh','-NoProfile','-NonInteractive','-File',str(script_path),
                          '-SelfTest'], capture=True, timeout=40)
        assert 'PASS copy fixtures 1 positive 5 negative' in result
        return '1 positive / 5 negative / synthetic ZIPs', dict(owner_files=False, recovery=False)

    def powershell():
        probe = ROOT/'tools/batch/windows/Caihong-ReadOnly.ps1'
        result = execute(['pwsh','-NoLogo','-NoProfile','-NonInteractive','-File',str(probe),
                          '-SelfTest'], capture=True, timeout=40)
        assert 'PASS offline PowerShell:' in result
        return 'Offline PowerShell fixtures only / no device', dict(windows_host=False,device=False)

    parallel([
        ("Mu FV original",lambda: mu_route.build(root,out/'mu-original',execute,False),"fetch"),
        ("Mu FV candidate",lambda: mu_route.build(root,out/'mu-candidate',execute,True),"fetch"),
        ("packed reader",lambda: round15.packed(root,out,execute),"historical DTB","tools"),
        ("H3 rebuild inputs",lambda: round15.h3(root),"fetch"),
        ("stage records",lambda: trace_test.check(out,execute)),
        ("low intervals",round18.geometry),
        ("probe contrast",lambda: round18.run(root,execute),"v15","v16","v18","historical DTB"),
        ("Windows parser",powershell),
        ("copy fixtures",copy_fixtures),
        ("entry sources",lambda: entry13("inputs"),"Unicorn","historical DTB"),
        ("return marker",lambda: entry13("replay"),"v18","historical DTB"),
        ("shim guard", shim_diff,"Unicorn","historical DTB","shim"),
        ("v2 lifetimes",lambda: lifetime_tests.check(root,out),"historical DTB","shim"),
        ("initrd consumers",lambda: initrd_replay.check(root,out,execute),"historical DTB","fetch"),
        ("RAM review",lambda: ram_review.check(root,results),"historical DTB","UFS rejection"),
        ("boot registration", lambda: round8.registration(root,execute), "fetch"),
        ("vendor synthetic", lambda: round8.vendor(execute)),
        ("boot route host", lambda: round9.prepare(root,out/"route",execute), "fetch"),
        ("BDS host", lambda: round8.bds(root,out/"bds",execute), "fetch"),
        ("boot sources", lambda: round8.sources(root), "overlay"),
        ("pre-menu signals", lambda: round8.signals(ws), "overlay"),
        ("GOP registration", lambda: menu_probe.registration(ws,execute), "overlay"),
        ("menu simulation", lambda: menu_probe.simulate(root/menu_probe.LIB,out,execute), "fetch"),
        ("silent timer", lambda: round7.simulate(root/menu_probe.LIB,out/"poll",execute), "fetch"),
        ("reset evidence", lambda: round7.signals(ws,root/menu_probe.LIB), "overlay"),
        ("handoff limits", lambda: round7.limits(results), "generated ADT","UFS rejection"),
        ("timer faults", lambda: menu_guard.check(root/menu_probe.LIB,out/"strict",execute), "fetch"),
        ("USB dependencies", lambda: evidence.dependencies(ws), "overlay"),
        ("frame bounds", lambda: evidence.display(root), "overlay"),
    ])

    def build(name, values):
        with ExitStack() as stack:
            for path in (ws / PROBE, ws / LOADER):
                stack.callback(path.write_bytes, path.read_bytes())
            return compile_one(name, values)

    def compile_one(name, values):
        opts = flags(values)
        manifest = {"FD_BASE":"0xa7100000", "FD_SIZE":"0x400000", "FD_BLOCKS":1024,
                    "DEVICE_MODEL":0, "ENABLE_SECUREBOOT":0, "PAD_RAMDISK_ONLY":1,
                    "PAD_UFS_BOOT":0, **opts}
        folder = "Build/caihongPkg"
        if values[0]:
            folder = manifest["PAD_PROBE_OUTPUT"] = "Build/batch-" + name
        if (ws / folder).exists():
            raise ValueError("refusing stale build directory " + folder)
        if "loader" not in sources:
            sources["baseline"] = (ws / PROBE).read_text()
            sources["loader"] = (ws / LOADER).read_text()
        (ws / LOADER).write_text(sources["loader"] + guard({
            "PAD_PROBE_HANDOFF_WATCHDOG": values[2], "PAD_KEEP_FIRMWARE_DISPLAY": values[4],
            "PAD_PROBE_UFS_FAT": 0}))
        if values[0]:
            source = sources["patched" if values[1] else "baseline"]
            checks = {k:v for k,v in opts.items() if k != "PAD_PROBE_RESET"}
            checks.update({"PAD_PROBE_UFS_" + k: 0 for k in ("READ","EARLY","GOP","FAT")})
            (ws / PROBE).write_text(source + guard(checks))
        args = ["-p", "Platforms/OnePlus/caihongPkg/caihong.dsc", "-a", "AARCH64",
                "-b", "RELEASE", "-t", "CLANGPDB", "-n", "4"]
        for k,v in manifest.items():
            args.extend(["-D", f"{k}={v}"])
        cmd = 'set -euo pipefail\n' + sources["env"] + 'cd "$WORKSPACE"\nexec build "$@"'
        execute(["bash", "-c", cmd, "build", *args])
        fd = ws / folder / "RELEASE_CLANGPDB/FV/SILICIUM_UEFI.fd"
        audit = json.loads(execute(["python3", "-I", "-", str(ws), str(out), str(values[0]), str(fd)],
                                   stdin=sources["inspect"], capture=True))
        digest = audit["fd_sha256"]
        if digest in builds:
            raise ValueError("duplicate firmware across distinct profiles")
        builds.add(digest)
        (out/("review-"+name+".fd")).write_bytes(fd.read_bytes())
        order = ">".join(audit["apriori"])
        return f"50 DDR / {order} / {digest[:12]}", dict(flags=manifest, audit=audit)

    for name, values in CASES.items():
        deps = ["bounded", "tools", "shim"]
        if values[1]:
            deps.append("probe preflight")
        run_step(name, lambda: build(name, values), *deps)

    run_step("early-gop", lambda: early.build_mark(ws,build,CASES["reset"],results["reset"]),
             "reset","GOP mock","menu path")


    run_step("menu-marker", lambda: menu_probe.new_build(ws,build,CASES["reset"],results["early-gop"]),
             "early-gop","menu simulation","GOP registration")
    names=[*CASES,"early-gop","menu-marker"]
    run_step("USB inventory", lambda: menu_probe.usb(results,names), *names)
    run_step("menu-guard", lambda: menu_guard.build_guarded(ws,build,CASES["reset"],results["menu-marker"]),
             "menu-marker", "timer faults")
    all_names = [*names, "menu-guard"]
    run_step("menu-poll", lambda: menu_guard.build_guarded(ws,build,CASES["reset"],
             results["menu-guard"],round7.polling,"menu-poll"), "menu-guard","silent timer")
    run_step("boot components",lambda: round7.chain(results,all_names+["menu-poll"]),
             *all_names,"menu-poll")
    ten = all_names + ["menu-poll"]
    run_step("boot FV dependencies", lambda: round8.inventory(results,ten), *ten)
    run_step("FV to LoadImage", lambda: round9.verify(results,ten), "boot route host",
             "boot FV dependencies", *ten)
    run_step("Mu routes vs FV", lambda: mu_route.compare(results,ten), "Mu FV original",
             "Mu FV candidate", "FV to LoadImage", *ten)
    run_step("protocol inventory", lambda: evidence.inventory(results,all_names),
             "USB dependencies", *all_names)

    parallel([
        ("R16 reader control",lambda: round16.cross_check(root,out,execute),"packed reader"),
        ("input lifetime",lambda: round17.check(ws,out,execute),"bounded"),
        ("USB snapshot",lambda: round16.signals(root),"USB dependencies"),
        ("FD bridge",lambda: round14.model(root,out,execute,results,ten),
         "entry sources","shim guard","boot components",*ten),
        ("exit records",lambda: round14.observe(out),"stage records"),
        ("H3 capacity",lambda: round14.layout(results,ten),"handoff limits",*ten),
    ])
    run_step("packed lifetimes",lambda: round15.lifetime(results),"packed reader","H3 capacity")
    run_step("early log inputs",lambda: round15.diagnostics(ws),"interactive")
    run_step("trial decision",lambda: round14.decision(results))
    run_step("UEFI trial review",lambda: round18.review(results),"trial decision","copy fixtures",
             "Windows parser","USB snapshot","early log inputs","exit records","input lifetime",
             "low intervals","probe contrast")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--check":
        stage_scripts()
        for name in PINS:
            if name != STAGE:
                subprocess.run(["bash", "-n"], input=simulation(name), text=True, check=True)
        validate(Path(sys.argv[2]).read_bytes())
        print("PASS pinned scripts, syntax and probe preflight only")
    elif len(sys.argv) == 1:
        with tempfile.TemporaryDirectory(dir=os.environ["RUNNER_TEMP"]) as tmp:
            batch(Path(tmp))
        sys.exit(int(any(row["status"] != "PASS" for row in results.values())))
    else:
        sys.exit("usage: run.py [--check path/to/PadProbeResetDxe.c]")
