"""OPD2404 Arch read-only hints. No root, shell, logs, raw memory or network."""
import json
from pathlib import Path

BASE = 0xd5100000
END = 0xd7c00000
FORMATS = {"a8r8g8b8", "x8r8g8b8", "a8b8g8r8", "x8b8g8r8", "r5g6b5", "r8g8b8"}


def read(path):
    try:
        with path.open("rb") as f:
            return f.read(512)
    except FileNotFoundError:
        return None


def integer(node, name):
    data = read(node/name)
    return int.from_bytes(data,"big") if data and len(data)==4 else None


def strings(node, key):
    return (read(node/key) or b"").rstrip(b"\0").split(b"\0")


def extent(node, dt):
    # Only direct, single, untranslated root / chosen / reserved-memory ranges.
    parent=node.parent
    if parent!=dt and (parent not in (dt/"chosen",dt/"reserved-memory") or
                       read(parent/"ranges") not in (None,b"")):
        return None
    nc=integer(parent,"#address-cells")
    ns=integer(parent,"#size-cells")
    if parent==dt/"chosen":
        if nc is None: nc=integer(dt,"#address-cells")
        if ns is None: ns=integer(dt,"#size-cells")
    if nc not in (1,2) or ns not in (1,2): return None
    reg=read(node/"reg") or b""
    if len(reg)!=4*(nc+ns): return None
    return int.from_bytes(reg[:4*nc],"big"),int.from_bytes(reg[4*nc:],"big")


def describe(node, dt):
    status=strings(node,"status")[0]
    fmt=strings(node,"format")[0].decode("ascii","replace")
    row={k:integer(node,k) for k in ("width","height","stride")}
    row.update(enabled=status in (b"",b"ok",b"okay"),format=fmt if fmt in FORMATS else "unknown")
    raw=extent(node,dt)
    ref=integer(node,"memory-region")
    if read(node/"memory-region") is not None:
        reserved=dt/"reserved-memory"
        nodes=[p for p in reserved.iterdir() if p.is_dir() and not p.is_symlink() and
               ref and ref in (integer(p,"phandle"),integer(p,"linux,phandle"))] if reserved.is_dir() else []
        region=extent(nodes[0],dt) if len(nodes)==1 else None
        if raw and raw!=region:
            row["conflicting_descriptions"]=True
        raw=region if region and (not raw or raw==region) else None
    row["range"]="unknown"
    if raw:
        a,n=raw
        if n>0 and BASE<=a<a+n<=END:
            row.update(range="inside_display",offset_B=a-BASE,region_B=n)
            if row["stride"] and row["height"]:
                row["rows_fit"]=row["stride"]*row["height"]<=n
        else:
            row["range"]="outside_or_empty"
    return row


def collect(sys):
    dt=sys/"firmware/devicetree/base"
    if b"oneplus,caihong" not in strings(dt,"compatible"):
        raise ValueError("Caihong DT unavailable or board mismatch")
    out={"source":"Arch live DT only","simplefb":[],"firmware_execution_proved":False}
    for p in (dt,dt/"chosen"):
        if not p.is_dir(): continue
        for child in sorted(p.iterdir()):
            if child.is_symlink() or not child.is_dir(): continue
            if b"simple-framebuffer" in strings(child,"compatible"):
                out["simplefb"].append(describe(child,dt))
    fb=sys/"class/graphics/fb0"
    out["current_fb0"]={}
    for field in ("stride","bits_per_pixel","virtual_size"):
        val=(read(fb/field) or b"").strip()
        parts=val.split(b",")
        if len(parts)==(2 if field=="virtual_size" else 1) and all(
                x.isdigit() and len(x)<=8 for x in parts):
            out["current_fb0"][field]=[int(x) for x in parts] if len(parts)==2 else int(val)
    out["scope"]="root + chosen; absence cannot exclude an earlier framebuffer"
    return out


if __name__=="__main__":
    try:
        print("Caihong display", json.dumps(collect(Path("/sys")),separators=(",",":")))
    except (OSError,ValueError) as error:
        raise SystemExit("No result: "+type(error).__name__+" (no root required; do not retry with sudo)")
