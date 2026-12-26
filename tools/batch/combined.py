"""Supplementary offline checks on versioned inputs. Never generate disk layouts."""
import json
import re
import tomllib
from pathlib import Path

from sources import ROOT, section

UP = "83d6ea5b9251d26afcfd7d17043fa1d9a4d85dca"
COMMON = "23b2049fcd9e30356161def84231334fb55ecca9"
DATA = ROOT/"docs/evidence/inputs.json"


def window(root, execute, bounded):
    # Reuse the same code and compiler settings as the 16,044-case regression.
    # Extend only the host return buffer to observe DarwinOutsideRanges.
    harness = section(bounded, "PRE='// Host-only", "    assert __debug__ and run()[0]==0")
    for before,after in [
        ("DarwinOutsideRanges(late,", "out[136]=DarwinOutsideRanges(late,"),
        ("memcpy(out+7,holes,sizeof(holes));",
         "memcpy(out+7,holes,sizeof(holes)); out[135]=other; memcpy(out+137,outside,sizeof(outside));"),
        ("ct.c_uint64*135", "ct.c_uint64*265")]:
        assert harness.count(before)==1
        harness = harness.replace(before,after)
    harness += "    evaluate(run)\n"
    prefix = Path(__file__).with_name("window_probe.py").read_text()
    msg = execute(["python3","-I","-B","-"],cwd=root/"mu/BoardDarwinBoot",
                  stdin="import pathlib\n"+prefix+"\n"+harness,capture=True)
    report=json.loads(msg)
    return f"2 ADT profiles / 5974 MiB / outside test {report['low_candidate_bytes']} B",report


def upstream(execute, fetch):
    prefix = section(fetch,"fetch_source() {","fetch_source breezeczz/")
    execute(["bash","-euc",prefix+f"fetch_source breezeczz/UniXNU-caihong up {UP}\n"])
    return "Pinned comparison source only", {"upstream":UP}


def common(execute, fetch):
    prefix = section(fetch,"fetch_source() {","fetch_source breezeczz/")
    execute(["bash","-euc",prefix+f"fetch_source UniXNU/UniXNU-sm8550-common common {COMMON}\n"])
    return "Pinned DTS include", {"common":COMMON}


def compare(root,execute):
    ids={}
    hz=[]
    for name in ("board","up"):
        def git(*args):
            return execute(["git","-C",str(root/name),*args],capture=True).strip()
        # The local Stage 1 overlay edits board.toml. Compare the committed files.
        config=tomllib.loads(git("show","HEAD:board.toml"))
        args=config["payload"]["kernel_args"]
        clock,=[int(s.split("=")[1]) for s in args if s.startswith("timebase-hz=")]
        hz.append(clock)
        ids[name]={p:git("rev-parse","HEAD:"+p) for p in
                   ("firmware","dts/opd2404.dts","package/PadDpuScanout.inc")}
        ids[name].update(timebase_hz=clock,commit=git("rev-parse","HEAD"))
    assert ids["board"]["commit"]==json.loads(DATA.read_text())["board_commit"]
    assert ids["up"]["commit"]==UP
    assert hz==[19200000,24000000],hz
    for p in ("firmware","dts/opd2404.dts"):
        assert ids["board"][p]==ids["up"][p],p
    assert ids["board"]["package/PadDpuScanout.inc"]!=ids["up"]["package/PadDpuScanout.inc"]
    return "Firmware + board DTS identical; kernel clock argument 19.2 -> 24 MHz",ids


def storage(root):
    archived=json.loads(DATA.read_text())
    parts=[(a,a+n) for a,n in archived["partitions"]]
    limit=251108786176//4096
    gaps=[b[0]-a[1] for a,b in zip(parts,parts[1:])]
    assert len(parts)==14 and min(gaps)==max(gaps)==0
    assert parts[-1]==(3769068,61305851) and limit-parts[-1][1]==5
    high=[(int(a,16),int(n,16)) for a,n in archived["arch_ram"] if int(a,16)>=1<<32]
    span=max(a+n for a,n in high)-min(a for a,n in high)
    for folder in (root/"board",root/"up"):
        u=tomllib.loads((folder/"board.toml").read_text())["userdata"]
        code=(folder/"package/DirectUfsData.inc").read_text()
        sizes={k:int(n) for k,n in re.findall(r'constexpr uint64_t kPad(\w+) = (\d+);',code)}
        assert "gPadDataLast != kPadDataLast" in code
        assert "gStoreGeometry.first != gPadBootLast + 1" in code
        assert "gPadDataFirst != gStoreGeometry.last + 1" in code
        triple=tuple(sizes[k] for k in ("BootBlocks","RootBlocks","MinDataBlocks"))
        assert triple==(262144,4456448,21495808)
        assert u["first_lba"]==parts[-1][0] and u["lba_bytes"]==4096
        assert (u["last_lba"],sizes["DataLast"])==(123786234,123785983)
        loader=(folder/"scripts/build_pad_storage_payload.py").read_text()
        want,=re.findall(r'if high - upper_start != (0x\w+):',loader)
        assert int(want,16)==14<<30 and span==6<<30
    # Pure arithmetic. No GPT, device, partition image or candidate addresses.
    def capacity(available):
        return available>=sum(triple)
    assert capacity(sum(triple)) and not capacity(sum(triple)-1)
    assert capacity(parts[-1][1]-parts[-1][0]) and not capacity(max(gaps))
    def matches(seq):
        return any(y-x==triple[0] and y==p and q-p==triple[1] and q==u and v-u>=triple[2]
                   for (x,y),(p,q),(u,v) in zip(seq,seq[1:],seq[2:]))
    assert not matches(parts)
    assert u["last_lba"]>=limit and sizes["DataLast"]>=limit
    return "BLOCKED as expected: 2 endpoints, occupied userdata, no triple, 14 vs 6 GiB",dict(
        board_last=u["last_lba"],data_last=sizes["DataLast"],disk_last=limit-1,
        userdata_last=parts[-1][1]-1,internal_gap_blocks=max(gaps),minimum_B=sum(triple)*4096,
        direct_ufs_eligible=False,existing_arch_occupies_userdata=True)


def display(root,execute):
    execute(["python3","-I","-B",str(ROOT/"tests/check_boot_display.py")])
    for folder in (root/"board",root/"up"):
        code=(folder/"package/PadDpuScanout.inc").read_text()
        assert "bootMapping->getPhysicalAddress() != padBase" in code
        assert "bootMapping->getLength() != 12000 * padHeight" in code
        base,tail=re.search(r"padBase = (0x\w+), padTail = padBase \+ (0x\w+);",code).groups()
        w,h,p=map(int,re.search(r"padWidth = (\d+), padHeight = (\d+), padPitch = (\d+);",code).groups())
        assert (w,h,p)==(3000,2120,9024)
        start,n=map(lambda v:int(v,16),json.loads(DATA.read_text())["ddr"]["Display_Reserved"])
        assert int(base,16)==start
        offset=int(tail,16)
        assert offset-w*4*h==4352 and n-offset-p*h==513536
        assert 12032*h-offset==63488
        assert [pitch for pitch in range(w*4,12033,4) if pitch*h<=offset]==[12000]
    return "Both DPU sources require 25440000 B; 12032 B/row overlaps by 63488 B",dict(
        display_verified=False,arch_tests=5,first_gap_B=4352,tail_gap_B=513536,
        gop_pitch_B=12000,alternative_pitch_B=12032,alternative_overlap_B=63488)
