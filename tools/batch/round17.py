"""Lifecycle constraints, not hardware authorization."""
from pathlib import Path
import hashlib

def check(ws,out,execute):
    src=ws/'BoardDarwinBoot/DarwinBootPkg/Driver'
    body=(src/'DarwinBoot.c').read_text()
    names=['ReadFile (Root, Request->KernelPath','ReadBootVideo (Video)',
           'AllocateSpan (HeadPrefix + Layout.Used','ZeroMem ((VOID *)(UINTN)Address',
           'Kernel.Segments[Index].FileOffset','FreePool (Image); Image = NULL;',
           'LocateInputs (Request, Inputs)','gBS->ExitBootServices (mImage, Key)']
    positions=[body.index(s) for s in names]
    assert positions==sorted(positions)
    spec=(src/'LoaderInputs.h').read_text()
    assert '!(Inputs[Index].State & DARWIN_INPUT_VERIFIED)' in spec
    start=body.index('STATIC\nVOID\nLocateInputs (')
    code=body[start:body.index('\n}',start)+2]
    assert hashlib.sha256(code.encode()).hexdigest()=='8e933fc7715dc1eeb0441ef3f30b16189c1e1e103d26217898e527d00ad17cb2'
    (out/'locate.inc').write_text(code)
    exe=out/'locate17'
    execute(['gcc','-std=gnu11','-O2','-Wall','-Werror','-I',out,
             Path(__file__).with_name('input17.c'),'-o',exe])
    status=execute([exe],capture=True).strip()
    assert status=='raw verified / packed located only / no release inferred'
    return status,dict(source_order=names,packed_last=77361,logical_last=524287,
        record_requested_on_device=None,early_release_verified=False,hardware=False)
