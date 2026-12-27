"""Extract the five pinned H3 shell steps. Preserve H3 checks and add a readback before cleanup."""
from pathlib import Path
import hashlib, os, subprocess, sys, textwrap
repo=Path(__file__).resolve().parents[2]
out=Path(os.environ['RUNNER_TEMP'])/'r16'
out.mkdir(exist_ok=True)
def pinned(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError('source changed: '+path.name)
    return raw.decode()

def steps():
    h=pinned(repo/'.github/workflows/caihong-8gb-h3.yml','ecca22cfc0c44b80bc82478808eeb78bff83362ac9c0975ab857ede1448e1c84')
    for i,step in enumerate(h.split('      - name: ')[1:6]):
        body=textwrap.dedent(step.split('        run: |\n',1)[1])
        if i==4:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
            from segments import instrument
            body=instrument(body)
            target='    count=h3_chunks(packed,image,ramdisk,where)'
            assert body.count(target)==1
            body=body.replace(target,target+"""
    reader=Path(os.environ['GITHUB_WORKSPACE'])/'tools/r16/readback.py'
    subprocess.run([sys.executable,'-IB',reader,packed,image,output,where,digest],check=True,timeout=300)
    require(h3_sha(kernel)==digest,'kernel changed during R16')
""")
            body=body.replace("return f'HOST-ONLY packed=","return f'R17-segments=match driver=match packed=")
        assert not '${{' in body
        p=out/f'{i}.sh'
        p.write_text(body)
        subprocess.run(['bash','-n',p],check=True)
        for block in body.split("<<'PY'\n")[1:]:
            compile(block.split('\nPY\n')[0],str(p),'exec')

def build():
    board=repo/'board'
    pad=pinned(board/'firmware/Platforms/OnePlus/caihongPkg/Drivers/PadInitrdDxe/PadInitrdDxe.c',
        '461e90a68ae37f5bc390cb2f2f5b54e17b9e8626da72909ca9549949c3cde5ed').splitlines(True)
    shared=pinned(board/'sources/UniXNU/package/UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.c',
        '6f6432417d15d9ffa445796245609c9dea61f300ca027c17691064e6be42dd2a').splitlines(True)
    (out/'pad.inc').write_text(''.join(pad[11:]))
    (out/'shared.inc').write_text(''.join(shared[23:36]+shared[54:116]+shared[128:190]+shared[210:347]))
    for name in ('initrd_host.c','packed_codec.h'):
        (out/name).write_bytes((repo/'tools/batch'/name).read_bytes())
    (out/'packed_checks.h').write_bytes((repo/'tools/r16/packed_checks.h').read_bytes())
    dtc=Path(subprocess.check_output(['brew','--prefix','dtc'],text=True).strip())
    tools=repo/'mu-tools'
    c=tools/'BaseTools/Source/C'
    subprocess.run(['cc','-std=gnu11','-O2','-fshort-wchar','-fno-strict-aliasing','-fwrapv',
        '-I',c/'Common','-I',c/'Include','-I',c/'Include/Common','-I',tools/'MdePkg/Include/AArch64',
        '-c',c/'Common/Decompress.c','-o',out/'codec.o'],check=True)
    subprocess.run(['cc','-std=gnu11','-O2','-DPACKED_HOST','-UNDEBUG','-I',dtc/'include',
        out/'initrd_host.c',out/'codec.o','-L',dtc/'lib','-lfdt','-o',out/'reader'],check=True)

if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    {'steps':steps,'build':build}[sys.argv[1]]()
