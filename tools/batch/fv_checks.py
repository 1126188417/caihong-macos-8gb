"""Extra checks run inside the isolated FV reader against actual compiled files."""
import re
import struct
import uuid


def inspect_stage(inner, sec, source, expect_probe, sections, only, pe64, sha):
    entries = re.findall(r'"(\w+)"\s*,\s*(0x\w+),\s*(0x\w+)',
                         source.split("// Other Memory Regions")[0])
    assert len(entries) == 50, "Stage 1 DDR count"
    for name, a, n in entries:
        data = struct.pack("<32sQQ", name.encode(), int(a,16), int(n,16))
        assert data in sec, "missing SEC range " + name
    ids = dict(timer="49ea041e-6752-42ca-b0b1-7344fe2546b7",
               probe="34508051-5c16-46c9-863d-8690f24d0264",
               simplefb="dcfd1e6d-788d-4ffc-8e1b-ca2f75651a92")
    apriori = "fc510ee7-ffdc-11d4-bd41-0080c73c8881"
    raw = only((b for t,b,h in sections(inner[apriori][1]) if t==0x19), "DXE APRIORI raw")
    assert len(raw)%16==0
    order = [str(uuid.UUID(bytes_le=raw[i:i+16])) for i in range(0,len(raw),16)]
    assert (ids["probe"] in order)==expect_probe
    if not expect_probe:
        del ids["probe"]
    actual = {}
    for name, key in ids.items():
        assert order.count(key)==1, "APRIORI " + name
        pe=pe64(only((b for t,b,h in sections(inner[key][1]) if t==16), name))
        actual[name]={"index":order.index(key),"pe_sha256":sha(pe)}
    indices = [v["index"] for v in actual.values()]
    assert indices==sorted(indices), "unexpected APRIORI order"
    app="9b665204-a133-47a2-9396-9e2b370a4e25"
    menu=pe64(only((b for t,b,h in sections(inner[app][1]) if t==16), "UniXNU"))
    # Search the decompressed inner FV files, not the Android input. A GUID
    # reference alone does not prove protocol publication or cable operation.
    protocol=uuid.UUID("d9d9ce48-44b8-4f49-8e3e-2a3b927dc6c1").bytes_le
    logger=uuid.UUID("434f695c-ef26-4a12-9eba-ddef0097497c").bytes_le
    usb=dict(logger_files=sum(logger in data for kind,data in inner.values()),
             logger_in_core=any(logger in data for kind,data in inner.values() if kind==0x05),
             menu_plugin="8d4e7f50-3a2c-4c9a-9e1b-50c4c8472d41" in inner,
             export_driver="f86fd647-df69-478a-a487-f8460245a673" in inner,
             guid_files=sum(protocol in data for kind,data in inner.values()))
    core = only((data for kind,data in inner.values() if kind==5), "DXE Core")
    def digest(data):
        return sha(pe64(only((b for t,b,h in sections(data) if t==16), "PE")))
    chain=dict(sec=sha(sec), core=digest(core), dispatch_observed=False,
               initrd=digest(inner["8f2aebe1-2dab-438b-a631-7bab1ed6f405"][1]),
               darwin=digest(inner["1b64af87-8415-4b57-9b16-680d70913b9f"][1]))
    return dict(chain=chain,ddr_ranges=len(entries),apriori=actual,apriori_sha256=sha(raw),dispatch_observed=False,
                menu_pe=sha(menu),usb=usb)
