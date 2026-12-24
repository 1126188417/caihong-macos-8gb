"""Stage 1 compile-only experiments. No disk access in the probe profiles."""
import hashlib
import re
import subprocess
from pathlib import Path

# Columns match the DSC variables below, not arbitrary command-line arguments.
KEYS = ("PAD_PROBE_RESET", "PAD_PROBE_HARDWARE_WATCHDOG", "PAD_PROBE_HANDOFF_WATCHDOG",
        "PAD_DISPLAY_HANDOFF", "PAD_KEEP_FIRMWARE_DISPLAY", "PAD_PANEL_ALPHA_PATTERN")
CASES = {
    "interactive": (0, 0, 0, 0, 0, 0),
    "reset":       (1, 0, 0, 0, 0, 0),
    "watch":       (1, 1, 1, 0, 0, 0),
    "display":     (1, 1, 1, 1, 0, 0),
    "keep":        (1, 1, 1, 1, 1, 0),
    "alpha":       (1, 1, 1, 1, 1, 1),
}
PROBE = Path("Platforms/OnePlus/caihongPkg/Drivers/PadProbeResetDxe/PadProbeResetDxe.c")
LOADER = Path("BoardDarwinBoot/DarwinBootPkg/Driver/DarwinBoot.c")
PIN = "19762f04faef4cdb172e457fdc28bd041cdbb170ed055251a963bd5e02392bc8"


def flags(values):
    reset, hw, handoff, display, keep, alpha = values
    if (any(x not in (0, 1) for x in values) or hw != handoff or
            handoff > reset or display > handoff or alpha > display or keep > display):
        raise ValueError("unsupported probe combination")
    return dict(zip(KEYS, values, strict=True))


def ram_probe(raw):
    """Move only the watchdog protocol out of nested UFS guards.
    In this RAM-only build no disk logging call or storage helper is needed.
    """
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("unexpected PadProbeResetDxe source")
    s = raw.decode()
    start = s.index("#if PAD_PROBE_HANDOFF_WATCHDOG\nSTATIC EFI_GUID mHandoffWatchdogGuid")
    end = s.index("\n#endif\n\n#if PAD_PROBE_UFS_GOP", start)
    block = s[start:end]
    if not block.endswith("#endif"):
        raise ValueError("unexpected protocol guards")
    s = s[:start] + s[end:]
    pos = s.index("STATIC VOID EFIAPI\nProbeDeadline")
    s = s[:pos] + block + "\n\n" + s[pos:]
    s = s.replace("STATIC UINTN ReadPadUfsBoot (VOID);", "")
    # Every standalone call saves logs to storage. Never enable UFS to fix linking.
    s, n = re.subn(r"(?m)^[ \t]*ReadPadUfsBoot \(\);$", "", s)
    if n != 27:
        raise ValueError(f"unexpected number of UFS log sites: {n}")
    return s


def check_cpp(source, values):
    # Check dependencies without executing target code. Full EDK compilation
    # later also verifies the real flags from the generated build system.
    opts = flags(values)
    code = re.sub(r"(?m)^#include .*", "", source)
    pp = subprocess.run(["cpp", "-P", "-undef", *[f"-D{k}={v}" for k,v in opts.items()], "-"],
                        input=code, text=True, capture_output=True, check=True).stdout
    expected = {"RefreshWatchdog (VOID)": values[1], "ArmWatchdog (UINTN": values[1],
                "mHandoffWatchdogGuid =": values[2], "PrepareWatchedHandoff (VOID)": values[2],
                "LogDisplayHandoff (": values[3], "RunPanelPattern (VOID)": values[5],
                "ReadPadUfsBoot": 0, "SaveHandoffLog": 0, "WriteBlocks": 0}
    bad = [key for key, present in expected.items() if (key in pp) != bool(present)]
    if bad:
        raise ValueError(f"{values} preprocessor mismatch: {bad}")


def guard(opts):
    return "\n" + "".join(
        f'#if !defined({k}) || {k} != {v}\n#error "batch: expected {k}={v}"\n#endif\n'
        for k, v in opts.items())


def validate(raw):
    patched = ram_probe(raw)
    for name, values in CASES.items():
        flags(values)
        if values[0]:
            check_cpp(patched, values)
    for bad in [(1,0,1,1,1,1), (1,1,1,0,0,1), (0,1,1,1,0,0)]:
        try:
            flags(bad)
        except ValueError:
            continue
        raise ValueError(f"invalid combination accepted: {bad}")
    return patched
