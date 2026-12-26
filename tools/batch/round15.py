"""Synthetic compressed data only. Reuse pinned H3 format and both initrd readers."""
from pathlib import Path
import re
import struct
import subprocess
from initrd_replay import checked

HERE=Path(__file__).resolve().parent
M=1<<20
PREFIX=18460672


def volume(parts,logical):
    b=bytearray(struct.pack('<8sQII',b'UNXNFAT1',logical,M,len(parts))+bytes(8*len(parts)))
    for i,part in enumerate(parts):
        struct.pack_into('<II',b,24+i*8,len(b),len(part))
        b.extend(part)
        b.extend(bytes(-len(b)%8))
    return bytes(b)


def packed(root,out,execute):
    d=out/'packed-host'
    d.mkdir()
    pad=checked(root/'board/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadInitrdDxe/PadInitrdDxe.c',
                '461e90a68ae37f5bc390cb2f2f5b54e17b9e8626da72909ca9549949c3cde5ed')
    shared=checked(root/'unixnu/package/UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.c',
                   '6f6432417d15d9ffa445796245609c9dea61f300ca027c17691064e6be42dd2a')
    (d/'pad.inc').write_text(''.join(pad[11:]))
    (d/'shared.inc').write_text(''.join(shared[23:36]+shared[54:116]+shared[128:190]+shared[210:347]))
    c=root/'tools/BaseTools/Source/C'
    obj=d/'decoder.o'
    exe=d/'host'
    execute(['gcc','-std=gnu11','-O2','-fshort-wchar','-fno-strict-aliasing','-fwrapv',
             '-I',c/'Common','-I',c/'Include','-I',c/'Include/Common',
             '-I',root/'tools/MdePkg/Include/X64','-c',c/'Common/Decompress.c','-o',obj])
    execute(['gcc','-std=c11','-O2','-Wall','-Werror','-DPACKED_HOST','-I',d,
             HERE/'initrd_host.c',obj,'-lfdt','-o',exe])
    def encode(i,n=M):
        p=d/'sample'
        q=d/'chunk'
        p.write_bytes(bytes([i])*n)
        q.unlink(missing_ok=True)
        execute([c/'bin/TianoCompress','-e','--uefi','-q','-o',q,p],timeout=30)
        return q.read_bytes()
    blocks=[encode(i) for i in range(4)]
    full=volume(blocks*64,256*M)
    small=volume(blocks[:2]+[encode(2,512)],2*M+512)
    report={}
    def run(name,data,mode='ok',prefix=0,tail=0,count=256):
        result=subprocess.run([exe,root/'stage.dtb',str(prefix),str(tail),mode],
             input=struct.pack('<Q',len(data))+data,capture_output=True,timeout=30)
        assert result.returncode==0,(name,result.returncode,result.stderr[-350:])
        msg=result.stdout.decode().strip()
        if mode=='ok':
            action,n,scratch,calls=msg.split()
            assert action=='decoded' and int(n)==count and int(calls)==count+2
            assert 0<int(scratch)<M
        else:
            assert msg==('pad-rejected' if mode=='reject' else 'not-published')
        report[name]=msg
    run('plain',full)
    run('unaligned',full,prefix=513,tail=17)
    run('prefix-limit',full,prefix=PREFIX)
    run('partial-last',small,count=3)
    run('past-limit',small,'reject',PREFIX+1)
    run('truncated',small[:-1],'reject')
    run('missing-service',full,'absent')
    for name,off,value in [('count',20,4),('offset',24,0),('chunk',16,512),('length',28,7)]:
        data=bytearray(small)
        struct.pack_into('<I',data,off,value)
        run(name,data,'reject')
    wrong=volume([encode(0,512)]+blocks[1:3],3*M)
    run('decoded-length',wrong,'size')
    scratch=int(report['plain'].split()[2])
    return f'12 host cases / 256 chunks / scratch {scratch} B / no kernel',dict(
        cases=report,scratch_B=scratch,synthetic_B=len(full),hardware=False)


def lifetime(results):
    from lifetimes import span,collision
    scratch=results['packed reader']['details']['scratch_B']
    size=results['H3 capacity']['details']['packed_B']
    assert size==39609000
    end=0xb7fff000
    tree=span(0xb6dfe000,149050)
    src=span(0xa8000000,4194768)
    kernel=span(src[0],results['H3 capacity']['details']['receipt']['bytes'])
    rows={}
    for prefix in (0,513,PREFIX):
        volume_range=(end-((size+prefix+4095)//4096)*4096,end)
        packed=span(volume_range[0]+prefix,size)
        hit=collision(tree,volume_range)
        assert hit==149050 and not collision(volume_range,src)
        assert not collision(kernel,volume_range) and collision(kernel,src)==4194768
        # Prefix can be discarded only after final consumers stop reading it.
        rows[str(prefix)]=dict(tree_hit_B=hit,tree_in_payload_B=collision(tree,packed),
            kernel_to_input_gap_B=volume_range[0]-kernel[1])
    slack=256*M-size-PREFIX-4096-M-scratch-(kernel[1]-kernel[0])
    assert slack>0
    return f'Tree overlaps all 3 fixed-end models / partial budget {slack} B left',dict(
        rows=rows,partial_slack_B=slack,real_layout=False,load_segments_verified=False)


def diagnostics(ws):
    # Inspect generated module build inputs, not just platform defaults.
    dsc=(ws/'Platforms/OnePlus/caihongPkg/caihong.dsc').read_text()
    assert 'AdvancedLoggerHdwPortLibNull.inf' in dsc and 'PcdAdvancedLoggerLocator|FALSE' in dsc
    assert re.search(r'DEFINE\s+PAD_PROBE_USB_LOG\s*=\s*0\s*$',dsc,re.M)
    assert 'AdvancedLogDxe.inf' in dsc
    plugin=''.join(checked(ws.parent/'unixnu/package/UniXNUPkg/Driver/AdvancedLogDxe/AdvancedLogDxe.c',
        'aa76c504a222cb79982dee09ab3cb913b33382da19cf07c68b99ddd9cf9d3745'))
    run=plugin.split('AdvancedLogRun (',1)[1]
    assert run.index('Gop == NULL')<run.index('CollectLog (&LogLen)')<run.index('gBS->CreateEvent (EVT_TIMER')
    assert 'QrEncodeData (' in plugin and '&gUniXNUMenuPluginProtocolGuid' in run
    base=ws/'Build/caihongPkg/RELEASE_CLANGPDB/AARCH64'
    candidates=[p for p in base.rglob('*') if 'padinitrddxe' in str(p).lower() and
                p.is_file() and (p.name.lower() in ('makefile','gnumakefile','static_library_files.lst')
                or p.suffix.lower() in ('.map','.rsp','.lst'))]
    make='\n'.join(p.read_text(errors='replace') for p in candidates)
    assert (base.parent/'FV/SILICIUM_UEFI.fd').stat().st_size==4194304
    names=sorted(set(re.findall(r'\b[A-Za-z0-9_]*(?:DebugLib|SerialPortLib)[A-Za-z0-9_]*\b',make)))
    null=any('debuglibnull' in n.lower() for n in names)
    return f'PadInitrdDxe {len(candidates)} files / '+(', '.join(names) or 'libraries unresolved')+' / no receiver proof',dict(
        names=names,null_hint=null,debug_disabled_hint='MDEPKG_NDEBUG' in make,
        independent_receiver_verified=False,port_null=True,usb_default=False,menu_needs_gop_and_timer=True)


def h3(root):
    workflow=(HERE.parents[1]/'.github/workflows/caihong-8gb-h3.yml').read_text()
    pins={}
    for sub in ('board','unixnu','tools','loader'):
        sha=subprocess.check_output(['git','-C',root/sub,'rev-parse','HEAD'],text=True).strip()
        assert sha in workflow,(sub,sha)
        pins[sub]=sha
    assert all(x in workflow for x in ('macos-26','kernel.prelink(ctx)','ramdisk.encode(image,packed)',
                                     'h3_chunks(packed,image','UNXNFAT1','--uefi'))
    return '4 matching source pins / H3 uses macOS / no current kernel binary',dict(
        pins=pins,rebuilt=False,combined_kernel_driver_read=False)
