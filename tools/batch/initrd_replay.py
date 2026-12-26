"""Paired read-only driver test. No fixed physical address is mapped."""
import hashlib
import subprocess
from pathlib import Path

from ram_review import DTB


def checked(path,expected):
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==expected, path.name
    return data.decode().splitlines(keepends=True)


def check(root,out,execute,raw=None):
    pad=checked(root/'board/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadInitrdDxe/PadInitrdDxe.c',
                '461e90a68ae37f5bc390cb2f2f5b54e17b9e8626da72909ca9549949c3cde5ed')
    shared=checked(root/'unixnu/package/UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.c',
                   '6f6432417d15d9ffa445796245609c9dea61f300ca027c17691064e6be42dd2a')
    tree=root/'stage.dtb'
    assert hashlib.sha256(tree.read_bytes()).hexdigest()==DTB
    folder=out/'initrd-host';folder.mkdir()
    (folder/'pad.inc').write_text(''.join(pad[11:]))
    (folder/'shared.inc').write_text(''.join(shared[23:36]+shared[54:61]+shared[65:67]+
                                             shared[128:190]+shared[210:347]))
    exe=folder/'pair'
    execute(['gcc','-std=c11','-O2','-Wall','-Werror','-I',str(folder),
             str(Path(__file__).with_name('initrd_host.c')),'-lfdt','-o',str(exe)],timeout=30)
    synthetic=raw is None
    if synthetic:
        # No boot media: a sector marker and zeros only. Real archived FAT replay is local.
        raw=bytearray(16<<20)
        raw[510:512]=b'\x55\xaa'
    else:
        assert hashlib.sha256(raw).hexdigest()=='860a75aa5ac15fd9617a906d7cf99ed4a452555f5e4042e749b1880ea21bd756'
    result=subprocess.run([str(exe),str(tree)],input=raw,stdout=subprocess.PIPE,check=True,timeout=15)
    assert result.stdout.strip()==b'raw initrd: independent=1 tree-last=1 media-last=0 prefix-preserved=1'
    return 'Pad NOT_FOUND vs raw BlockIo / media-last loses FDT / prefix retained',dict(
        synthetic_media=synthetic, mock_services=True,physical_write=False,device_boot=False)
