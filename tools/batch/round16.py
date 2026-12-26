"""Exercise the R16 macOS reader on synthetic Linux fixtures and audit USB logging dependencies."""
from pathlib import Path
import hashlib
import subprocess
import round15

HERE=Path(__file__).resolve().parent


def cross_check(root,out,execute):
    d=out/'packed-host'
    source=(HERE/'initrd_host.c').read_text()
    assert source.count('#include "packed_checks.h"')==1
    (d/'reader.c').write_text(source.replace('#include "packed_checks.h"','#include "r16.h"'))
    (d/'r16.h').write_bytes((HERE.parent/'r16/packed_checks.h').read_bytes())
    exe=d/'reader'
    execute(['gcc','-std=gnu11','-O2','-Wall','-Werror','-DPACKED_HOST','-I',HERE,
             d/'reader.c',d/'decoder.o','-lfdt','-o',exe])
    c=root/'tools/BaseTools/Source/C/bin/TianoCompress'
    packed=d/'r16.bin'
    raw=d/'source.bin'
    reader=d/'result.bin'
    # A unique sector pattern for each of the 256 logical blocks.
    parts=[]
    with raw.open('wb') as target:
        for i in range(256):
            block=bytes([i])*round15.M
            target.write(block)
            (d/'chunk.in').write_bytes(block)
            item=d/'chunk.out'
            item.unlink(missing_ok=True)
            execute([c,'-e','--uefi','-q','-o',item,d/'chunk.in'],capture=True,timeout=20)
            parts.append(item.read_bytes())
    packed.write_bytes(round15.volume(parts,256*round15.M))
    run=[exe,packed,raw,reader]
    n,scratch,calls=map(int,execute(run,capture=True,timeout=90).split())
    assert n==256 and scratch>0 and calls==766
    def digest(p):
        with p.open('rb') as f:
            return hashlib.file_digest(f,'sha256').digest()
    assert digest(raw)==digest(reader)
    reader.unlink()
    with raw.open('r+b') as f:
        f.seek(113*round15.M+18)
        f.write(b'\xff')
    bad=subprocess.run(run,capture_output=True,timeout=90)
    assert bad.returncode==1 and b'mismatch at logical chunk 113' in bad.stderr
    return 'Synthetic 256 unique blocks / 255 boundaries / wrong reference rejected at 113',dict(
        decodes=calls,scratch_B=scratch,macos=False,real_kernel=False)


def signals(root):
    src=root/'board/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadUsbLogDxe/PadUsbLogDxe.c'
    data=src.read_bytes()
    assert hashlib.sha256(data).hexdigest()=='009f0e0e0ed42ddd711e425cae4d1cf1d9fcf4d498af5bf1e5367412d311b689'
    text=data.decode()
    entry=text.split('PadUsbLogEntry (',1)[1]
    assert entry.index('LocateProtocol') < entry.index('SnapshotLog (Log)') < entry.index('ArmCallSmc')
    export=text.split('Export (EFI_USB_DEVICE_PROTOCOL',1)[1].split('PadUsbLogEntry (',1)[0]
    assert export.index('Usb->Start') < export.index('WaitUsb (Usb, StartedAt') < export.index('Send (Usb, StartedAt')
    assert '15000000000ULL' in text and '(256 * 1024)' in text
    assert 'UINT32 LogBytes;' in text and 'CHAR8 Signature[8];' in text
    return 'DXE snapshot before USB start / 15 s wait budget / reset requested / no early proof',dict(
        source_only=True,verified_receiver=False,early_stage_coverage=False)
