"""Host-only FV -> variable store -> BDS -> intercepted LoadImage. No StartImage."""
import hashlib
import struct
import subprocess
import uuid

from fv_checks import BOOT_FILES

from early import HERE
from round8 import DXE, BDS

LIB = 'MdeModulePkg/Library/UefiBootManagerLib/'
PINS = {
    DXE: '963f11e21e5cd467217d216b64c3097875e4464a8245fc46508bb6540f66923d',
    BDS: '359b9e20ecbb0c309989696cd18f1f46732a3030ee898e6113b967c89bce6fb1',
    'BmLoadOption.c': 'f6ffaf17effbaca1c6a6beb729fe9b803c0cc71f3ba0633a78fa9b6bb15afb40',
    'BmMisc.c': 'efcc3eb8f40ff48f19f824ef6dbc136de8cf272d4012deea5488de8e8b6fb637',
    'BmBoot.c': '682a516f262acff728fe3225ce945543e16c2191e5b237f66fb34e8266dda768',
}
EXPECTED = ['direct','fallback','missing-file','first-hit-no-path','option-write',
            'order-write','orphan-retry','reuse','inactive','app-category',
            'zero-path-length','wrong-fv-file','reject-driver']


def fixture():
    # Header fields only. No code, sections or executable image.
    data = bytearray(384)
    struct.pack_into('<H58xI', data, 0, 0x5a4d, 64)
    struct.pack_into('<IH18xH66xH', data, 64, 0x4550, 0xaa64, 0x20b, 10)
    return data


def prepare(root, out, execute):
    out.mkdir()
    core = root/'mu/Mu_Basecore'

    def checked(name):
        path = root/DXE if name == DXE else core/(name if name == BDS else LIB+name)
        src = path.read_text()
        assert hashlib.sha256(src.encode()).hexdigest() == PINS[name], name
        return src.splitlines(keepends=True)

    target = uuid.UUID(BOOT_FILES['application']).bytes_le
    (out/'target.inc').write_text(','.join(str(b) for b in target))
    # Line windows on byte-pinned, newline-normalized source. No rewritten conditions.
    lo = checked('BmLoadOption.c')
    parts = checked(DXE)[28:] + lo[11:26] + checked('BmMisc.c')[489:504]
    for first, last in [(551,590), (641,696), (714,751), (771,790), (803,851),
                        (865,934), (947,1044), (1055,1063), (1135,1214), (1225,1248),
                        (1261,1281), (1297,1357), (1379,1444)]:
        assert lo[last-1] == '}\n', (first,last)
        parts += lo[first-1:last]
        if first == 1055:
            parts += lo[1064:1070]  # BM_COLLECT_LOAD_OPTIONS_PARAM
    (out/'route.inc').write_text(''.join(parts))
    (out/'selection.inc').write_text(''.join(checked(BDS)[376:439]))
    # Non-BBS block only, through the request and temporary buffer cleanup.
    (out/'load.inc').write_text(''.join(checked('BmBoot.c')[2051:2096]) + '}\n')
    exe = out/'route-host'
    execute(['gcc','-std=c11','-O2','-fshort-wchar','-fno-strict-aliasing','-Wall','-Werror',
             '-I',str(out),str(HERE/'route_host.c'),'-o',str(exe)],timeout=30)
    result = subprocess.run([str(exe)],input=fixture(),stdout=subprocess.PIPE,check=True,timeout=5)
    assert result.stdout.decode('ascii').splitlines() == EXPECTED
    return f'{len(EXPECTED)} linked host paths / header fixture only', dict(
        cases=EXPECTED, real_variables=False, image_started=False, synthetic_header=True)


def verify(results, names):
    assert len(names) == len(set(names)) == 10
    seen = set()
    for name in names:
        audit = results[name]['details']['audit']
        receipt = audit['route']
        assert 'error' not in receipt, (name, receipt)
        assert receipt['cases'] == EXPECTED and receipt['image_started'] is False, name
        assert receipt['request_sha256'] == audit['menu_pe'] == audit['boot']['application']['pe'], name
        seen.add(receipt['request_sha256'])
    assert len(seen) == 4, 'unexpected number of distinct menu PE variants'
    return f'{len(names)} FV inputs / {len(seen)} unique PEs / simulated LoadImage only', dict(
        profiles=len(names), distinct_pe=len(seen), cases_per_profile=len(EXPECTED),
        real_variables=False, image_started=False, hardware=False)
