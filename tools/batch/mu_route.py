"""Linked Mu FV path, before and after a host-only registrar change."""
import hashlib
import subprocess
from early import HERE
from round9 import EXPECTED, prepare, fixture

EXTRA = ['pe-section','raw-fallback','both-read-errors','stale-media','resolved-missing-file',
         'stale-memmap','adjusted-missing-file','no-usable-volume']
VARIANTS = ('mu-original','mu-candidate')


def labels(fix):
    return [('skip-pathless' if fix and s=='first-hit-no-path' else s) for s in EXPECTED]+EXTRA


def build(root, out, execute, fix):
    core = root/'mu/Mu_Basecore'
    # Materialize the exact R9 snippets in this variant's own directory.
    prepare(root,out,execute)
    def source(path, pin):
        text = (core/path).read_text()
        assert hashlib.sha256(text.encode()).hexdigest()==pin, path
        return text.splitlines(keepends=True)
    bm = source('MdeModulePkg/Library/UefiBootManagerLib/BmBoot.c',
                '682a516f262acff728fe3225ce945543e16c2191e5b237f66fb34e8266dda768')
    lib = source('MdePkg/Library/DxeServicesLib/DxeServicesLib.c',
                 'b9ebd99435934a1ad8d90b9c6d68343f0ec4758dfb0cac6caa230d489ddef42f')
    # Preserve the FV branch and its Finish cleanup; omit unrelated filesystem,
    # LoadFile, USB, network branches and their private locals.
    selected = ''.join(bm[173:264]+bm[275:299])
    selected += '''
static EFI_DEVICE_PATH_PROTOCOL *BmGetNextLoadOptionDevicePath(
    EFI_DEVICE_PATH_PROTOCOL *FilePath, EFI_DEVICE_PATH_PROTOCOL *FullPath){
'''+''.join(bm[1821:1831])+'  return NULL;\n}\n'
    selected += ''.join(lib[604:615]+lib[616:624]+lib[631:643]+lib[644:645]+
                        lib[647:716]+lib[927:944])
    (out/'mu-fv.inc').write_text(selected)
    opts = ['-DMU_FV']
    if fix:
        path = out/'route.inc'
        src = path.read_text()
        for handle in ('Loaded->DeviceHandle','Handles[Index]'):
            call_site = f'FvHasFile ({handle}, File)'
            assert src.count(call_site)==1
            src = src.replace(call_site, call_site+f' && (DevicePathFromHandle ({handle}) != NULL)')
        path.write_text(src)
        opts.append('-DPATH_FIX')
    exe=out/'route-host'
    execute(['gcc','-std=c11','-O2','-fshort-wchar','-fno-strict-aliasing','-Wall','-Werror',
             *opts,'-I',str(out),str(HERE/'route_host.c'),'-o',str(exe)],timeout=30)
    result=subprocess.run([str(exe)],input=fixture(),stdout=subprocess.PIPE,check=True,timeout=5)
    assert result.stdout.decode('ascii').splitlines()==labels(fix)
    return f'{len(labels(fix))} host paths / pathless fallback={fix}', dict(
        cases=labels(fix),host_only=True,fix=fix,real_variables=False,image_started=False)


def compare(results,names):
    assert len(names)==len(set(names))==10
    for name in names:
        audit=results[name]['details']['audit']
        for i,key in enumerate(VARIANTS):
            info=audit['mu_routes'][key]
            assert 'error' not in info, (name,key,info)
            assert info['cases']==labels(bool(i)), (name,key)
            assert info['request_sha256']==audit['menu_pe'] and info['bytes']==audit['route']['bytes']
            assert not info['image_started']
    return '10 FVs / original vs path-aware host / same PE request',dict(
        profiles=len(names),cases_per_variant=len(labels(False)),firmware_modified=False)
