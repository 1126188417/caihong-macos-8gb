"""Run inside a temporary copy of the pinned C-loader host test, never on a tablet."""
import json
import re
import sys
import tomllib

root = pathlib.Path.cwd().parents[1]
sys.path.insert(0, str(root / "unixnu/scripts"))
from unixnu import devicetree

def generate(folder, variant):
    config = tomllib.loads((folder / "board.toml").read_text())
    props = config["payload"]["adt"]
    dts = (folder / "dts/opd2404.dts").read_text()
    if variant != "original":
        # The DT range is an envelope. The excluded table is mandatory for holes.
        dts, n = re.subn(r'memory@(?:900000000|a00000000)\s*\{\s*device_type = "memory";\s*reg = <(?:0x9 0x0 0x1|0xa 0x0 0x2) 0x0>;',
                         'memory@880000000 { device_type = "memory"; reg = <0x8 0x80000000 0x1 0x80000000>;', dts)
        assert n == 1
        props.update(owned_memory_size=hex(6<<30), owned_memory_excluded_ranges=64,
                     owned_memory_outside_ranges=64)
        if variant == "missing": del props["owned_memory_excluded_ranges"]
        if variant == "short": props["owned_memory_outside_ranges"] = 16
        if variant == "oversized": props["owned_memory_size"] = hex(8<<30)
    with tempfile.TemporaryDirectory() as td:
        path = pathlib.Path(td)/"input.dts"
        path.write_text(dts)
        subprocess.run(["dtc","-q","-I","dts","-O","dtb","-i",root/"common/dts",
                        "-o",path.with_suffix(".dtb"),path], check=True)
        return devicetree.generate(path.with_suffix(".dtb"), config, unique_chip_id="1")


def evaluate(run):
    source = (root/"mu/Platforms/OnePlus/caihongPkg/Library/MemoryMapLib/MemoryMapLib.c").read_text()
    free = sorted((int(a,16),int(a,16)+int(n,16)) for a,n in re.findall(
        r'"PadRam\d+"\s*,\s*(0x\w+),\s*(0x\w+),\s*AddMem, SYS_MEM, SYS_MEM_CAP, Conv,',source))
    assert len(free)==10 and [p for p in free if p[0]>=LO]==base
    low = [(a,b) for a,b in free if b<=LO]
    mapped = b"".join(desc(a,b) for a,b in free)
    expected = sum(b-a for a,b in low)
    results = {}
    for name in ("board","up"):
        folder = root/name
        for variant in ("original","missing","short","oversized"):
            rc,_ = run(data=mapped,blob=generate(folder,variant))
            assert rc==(3 if variant=="oversized" else 10), (name,variant,rc)
        blob = generate(folder,"candidate")
        for size in (159596544,377700352):
            rc,r = run(data=mapped,image=size,blob=blob)
            assert rc==0 and r[1]==LO and r[2]==6144*M and r[4]==5974*M, (name,rc,list(r[:6]))
            assert r[5]==2 and list(r[7:11])==[LO+759*M,9*M,LO+863*M,161*M]
            assert r[135]==expected and r[136]==len(low), (r[135],r[136],expected)
            assert sorted((r[137+2*i],r[137+2*i]+r[138+2*i]) for i in range(r[136]))==low
            assert struct.unpack_from("<Q",blob,r[6])[0]==6144*M
            rc,r = run(data=mapped,image=size,blob=blob,deny=1)
            assert rc==0 and r[2]==5632*M
        rc,r=run(data=full,blob=blob)
        assert rc==0 and r[135]==0 and r[136]==0
        results[name]=dict(accepted=5,rejected=4)
    print(json.dumps(dict(variants=results,span_MiB=6144,usable_MiB=5974,excluded_MiB=[9,161],
                          low_candidate_bytes=expected,low_ranges=len(low),xnu_adoption_verified=False)))
