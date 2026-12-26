"""Extra checks run inside the isolated FV reader against actual compiled files."""
import hashlib
import re
import subprocess
import struct
import uuid


def inspect_stage(inner, sec, source, expect_probe, sections, only, pe64, sha, out_dir):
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
    boot = {}
    for name, guid in BOOT_FILES.items():
        if guid not in inner:
            continue  # report missing role in the independent batch check
        kind, data = inner[guid]
        parts = list(sections(data))
        image = pe64(only((b for t,b,h in parts if t == 16), name))
        assert order.count(guid) <= 1, name
        boot[name] = dict(kind=kind, pe=sha(image),
                          index=order.index(guid) if guid in order else None,
                          depex=[depex(b) for t,b,h in parts if t == 0x13])
        if name == 'registrar':
            boot[name]['app_ref'] = uuid.UUID(app).bytes_le in image
    providers = {}
    for role, key in PROVIDERS.items():
        kind, data = inner[key]
        assert kind == 7 and order.count(key) == 1, role
        providers[role] = dict(index=order.index(key), pe=digest(data))
    serial = uuid.UUID('bb25cf6f-f1d4-11d2-9a0c-0090273fc1fd').bytes_le
    serial_hits = sorted(k for k, (_,data) in inner.items() if serial in data)
    mu_routes = {key:replay_menu(out_dir,menu,key) for key in ('mu-original','mu-candidate')}
    return dict(mu_routes=mu_routes,route=replay_menu(out_dir, menu), boot=boot,providers=providers,
                serial_refs=serial_hits,chain=chain,ddr_ranges=len(entries),
                apriori=actual,apriori_sha256=sha(raw),dispatch_observed=False,
                menu_pe=sha(menu),usb=usb)

BOOT_FILES = {
    "registrar": "29b950cf-586d-49ea-9d71-f88645ccdaf6",
    "application": "9b665204-a133-47a2-9396-9e2b370a4e25",
    "bds": "6d33944a-ec75-4855-a54d-809c75241f6c",
    "variables": "cbd2e4d5-7068-4ff5-b462-9822b4ad8d60",
}
PROVIDERS = {
    'pcd': '80cf7257-87ab-47f9-a3fe-d50b76d89541',
    'hii': '348c4d62-bfbd-4882-9ece-c80bb1c4783b',
}
PCD = '13a3f0f6-264a-3ef0-f2e0-dec512342f34'
BDS_DEPS = {PCD, '0fd96974-23aa-4cdc-b9cb-98d17750322a',  # HII String
            'ef9fc172-a1b2-4693-b327-6d32fc416042',        # HII Database
            '587e72d7-cc50-4f79-8209-ca291fc1a10f',        # HII Config Routing
            '81d1675c-86f6-48df-bd95-9a6e4f0925c3'}        # Variable Policy
ARCH = {
    "1e5668e2-8481-11d4-bcf1-0080c73c8881": "Variable",
    "6441f818-6362-4e44-b570-7dba31dd2453": "VariableWrite",
}


def depex(data):
    """Decode the PI boolean DXE_DEPEX subset used here, not BEFORE/AFTER/SOR."""
    ops = {3: 'AND', 4: 'OR', 5: 'NOT', 6: 'TRUE', 7: 'FALSE'}
    pos = depth = 0
    tokens = []
    while pos < len(data):
        op = data[pos]
        pos += 1
        if op == 8 and depth == 1 and pos == len(data):
            return tokens
        if op == 2:
            key = str(uuid.UUID(bytes_le=data[pos:pos+16]))
            pos += 16
            tokens.append(ARCH.get(key, key))
            depth += 1
        elif op in ops:
            used = 2 if op in (3, 4) else int(op == 5)
            if depth < used:
                raise ValueError('DEPEX stack underflow')
            depth += 1 - used
            tokens.append(ops[op])
        else:
            raise ValueError('unexpected DXE_DEPEX or invalid END')
    raise ValueError('missing DEPEX END')


def requires_pair(tokens):
    # Truth table bits: neither, read only, write only, both.
    masks = {'Variable': 0b1010, 'VariableWrite': 0b1100, 'TRUE': 15, 'FALSE': 0}
    stack = []
    for op in tokens:
        if op in masks:
            stack.append(masks[op])
        elif op == 'NOT':
            stack[-1] ^= 15
        elif op in ('AND', 'OR'):
            a, b = stack.pop(), stack.pop()
            stack.append(a & b if op == 'AND' else a | b)
        else:
            return False
    return stack == [0b1000] and {'Variable', 'VariableWrite'} <= set(tokens)


def conjunction(expressions, required):
    # The linked image includes library DEPEX. Reject substitutions, missing
    # terms and OR/NOT, regardless of the order of the AND operands.
    if len(expressions) != 1:
        return False
    terms = expressions[0]
    return (len(terms) == 2*len(required)-1 and terms.count('AND') == len(required)-1
            and set(terms) - {'AND'} == required)


def validate_boot(rows, menu_pe):
    assert rows.keys() == BOOT_FILES.keys(), 'missing boot module: ' + str(BOOT_FILES.keys()-rows.keys())
    for role, row in rows.items():
        assert row['kind'] == (9 if role == 'application' else 7), role
        assert len(row['depex']) <= 1, role
    app, reg = rows['application'], rows['registrar']
    assert app['pe'] == menu_pe and not app['depex'] and app['index'] is None
    assert reg['app_ref'] and reg['index'] is None, 'registrar FV target or dispatch mode'
    assert conjunction(reg['depex'], {'Variable','VariableWrite',PCD}), reg['depex']
    # With PCD ready the two original variable prerequisites must still be necessary.
    assert requires_pair(['TRUE' if t == PCD else t for t in reg['depex'][0]])
    assert conjunction(rows['variables']['depex'], {PCD}), rows['variables']['depex']
    assert conjunction(rows['bds']['depex'], BDS_DEPS), rows['bds']['depex']
    vi, bi = rows['variables']['index'], rows['bds']['index']
    assert vi is not None and bi is not None and vi < bi, 'APRIORI variables/BDS'


def replay_menu(folder, menu, variant='route'):
    # Keep each existing FV audit independent. Only the route gate consumes this record.
    try:
        proc = subprocess.run([str(folder/variant/'route-host'),'--pipe'], input=menu,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return dict(error=type(exc).__name__)
    if proc.returncode:
        return dict(error='route-host', code=proc.returncode)
    captured = proc.stdout[:len(menu)]
    if captured != menu:
        return dict(error='LoadImage buffer differs from FV PE')
    labels = proc.stdout[len(menu):].splitlines()
    if not labels or any(not re.fullmatch(rb'[a-z-]{1,32}', item) for item in labels):
        return dict(error='unexpected route output')
    return dict(request_sha256=hashlib.sha256(captured).hexdigest(), bytes=len(captured),
                cases=[item.decode('ascii') for item in labels], image_started=False)
