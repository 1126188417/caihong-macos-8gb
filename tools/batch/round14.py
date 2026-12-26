"""Host-only integration. No boot image, physical addresses dereferenced or device I/O."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[1]/'docs/evidence'


def model(root, out, execute, results, ten):
    rows = {name: results[name]['details']['audit'] for name in ten}
    paths = {}
    for name, row in rows.items():
        assert row['fd_bytes'] == 4194304
        paths[name] = row['fd_sha256']
    assert len(set(paths.values())) == len(paths) == 10
    report = json.loads(execute([str(root/'env/bin/python'),'-I','-B',str(HERE/'round14.py'),
                    str(root/'stage.dtb'),str(out/'shim_guard.bin'),str(out)],
                    stdin=json.dumps(paths),capture=True,timeout=100))
    assert report['copies'] == paths and len(report['blocked']) == 9
    return '10 real FD byte copies in Unicorn / 9 refusals / no firmware execution', report


def emulate(tree, code, out, pins):
    sys.path.insert(0,str(HERE))
    import entry13 as entry
    from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_PROT_READ, UC_PROT_WRITE, UC_PROT_EXEC
    from unicorn import arm64_const as arm
    from shim_diff import reg, SIZE, BASE, LIMIT
    assert len(code)==464 and entry.validate(tree)
    pc, x0 = entry.PC, entry.F
    dt = entry.fixture(tree)
    digest = lambda data: hashlib.sha256(data).hexdigest()
    def route(blob, image, pin, here=pc, tags=None, grant=None):
        pair = entry.inspect(here,x0,{x0:blob})
        if not isinstance(pair,tuple):
            return pair
        lo,hi = pair
        if hi-lo != 16<<20:
            return 'length'
        if len(image)!=SIZE or digest(image)!=pin:
            return 'identity'
        if tags is None:
            return 'unknown-tags'
        if grant!=(BASE,LIMIT):
            return 'unknown-target'
        # All non-ABI parameters are derived or explicitly synthetic. Map code
        # executable, FD output non-executable, FDT read-only. Never enter FD.
        u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
        u.mem_map(here,SIZE+4096,UC_PROT_READ|UC_PROT_EXEC)
        u.mem_write(here,code)
        u.mem_write(here+len(code),image)
        u.mem_map(BASE,SIZE,UC_PROT_WRITE|UC_PROT_READ)
        u.mem_map(x0,(len(blob)+4095)&~4095,UC_PROT_READ)
        u.mem_write(x0,blob)
        for i,v in enumerate([x0,len(blob),lo,hi-lo,*tags,*grant,len(code)+SIZE,1]):
            u.reg_write(reg(i),v)
        u.emu_start(here,here+len(code),count=1100000)
        end=u.reg_read(arm.UC_ARM64_REG_PC)
        assert here<=end<here+len(code) and u.mem_read(end,4)==b'\0\0\0\x14'
        assert u.reg_read(reg(0))==x0 and u.mem_read(x0,len(blob))==blob
        assert u.mem_read(here+len(code),SIZE)==image
        status=u.reg_read(reg(19))
        if status!=8:
            assert u.mem_read(BASE,SIZE)==bytes(SIZE)
            return 'guard-'+str(status)
        assert u.mem_read(BASE,SIZE)==image
        return digest(u.mem_read(BASE,SIZE))
    copies={}
    synthetic=dict(tags=(0xb6000000,64),grant=(BASE,LIMIT))
    for name,pin in pins.items():
        image=(out/('review-'+name+'.fd')).read_bytes()
        copies[name]=route(dt,image,pin,**synthetic)
        assert copies[name]==pin
    def try_case(**kw):
        return route(kw.pop('dt',dt),kw.pop('fd',image),pin,**{**synthetic,**kw})
    blocked=dict(no_tags=try_case(tags=None),no_grant=try_case(grant=None),
        old_pc=try_case(here=0xa7108000),short=try_case(dt=dt[:-1]),
        length=try_case(dt=entry.fixture(tree,hi=entry.END-1)),
        over_tree=try_case(tags=(x0,64)),over_target=try_case(tags=(BASE,64)),
        wrong_fd=try_case(fd=bytes([image[0]^1])+image[1:]),
        over_source=try_case(tags=(pc,64)))
    assert list(blocked.values())==['unknown-tags','unknown-target','overlap','structure',
        'length','guard-6','guard-4','identity','guard-5'],blocked
    return dict(copies=copies,blocked=blocked,device=False,firmware_executed=False)


def observe(out):
    # Independent receiver survives a host producer exit. Every possible cut
    # including a partial final record must retain only the confirmed prefix.
    from receipt import RECORD, STAGES, assess
    exe=out/'trace-host'
    raw=subprocess.check_output([str(exe),'normal'],timeout=4)
    assert len(raw)==7*RECORD.size
    with tempfile.TemporaryDirectory(dir=out) as folder:
        file=Path(folder)/'receiver.bin'
        for i in range(len(raw)+1):
            with file.open('wb') as stream:
                p=subprocess.run([sys.executable,'-ISB','-c',
                    'import os,sys; data=sys.stdin.buffer.read(); os.write(1,data); os._exit(17)'],
                    input=raw[:i],stdout=stream,timeout=5)
            assert p.returncode==17 and file.read_bytes()==raw[:i]
            verdict=assess(file.read_bytes(),0x1234,'xnu')
            count,tail=divmod(i,RECORD.size)
            assert verdict['valid_records']==count
            assert verdict['last']==(STAGES[count-1] if count else None)
            assert verdict['status']==('truncated' if tail else
                'silent' if not count else 'complete' if count==7 else 'partial')
            assert verdict['verdict']!='target-recorded' and not verdict['device_proof']
    return '141 host exit offsets / prefix only / hardware receiver unknown',dict(
        offsets=len(raw)+1,hardware_receiver=False,reset_survival=None)


def layout(results, ten):
    from lifetimes import span, collision
    ddr=json.loads((EVIDENCE/'inputs.json').read_text())['ddr']
    def region(name):
        return span(*(int(s,16) for s in ddr[name]))
    fd=region('UEFI_FD')
    kernel=region('Kernel')
    assert kernel==(0xa8000000,0xb8000000) and fd==(0xa7100000,0xa7500000)
    receipts=json.loads((EVIDENCE/'ci.json').read_text())['kernel_receipts']
    h3,=[row for row in receipts if row['id']==50590228293]
    assert h3['sha256']=='15d3ef64ee93f98852247d75eeb12795af8e67561f8b194bc3c0211e894460a4'
    assert h3['bytes']==142770176
    for k in ten:
        row=results[k]['details']
        assert row['audit']['fd_bytes']==fd[1]-fd[0]
        assert row['flags']['PAD_UFS_BOOT']==0 and row['flags']['PAD_RAMDISK_ONLY']==1
    # Capacity hypotheses, NOT actual loader destinations or simultaneous lifetimes.
    packed=39609000
    rd=span(0xb6fff000,16<<20)
    low=span(kernel[0],h3['bytes'])
    src=span(kernel[0],464+fd[1]-fd[0])
    assert not collision(fd,low) and not collision(low,rd)
    assert collision(low,src)==4194768
    assert packed>rd[1]-rd[0] and packed+h3['bytes']<kernel[1]-kernel[0]
    assert results['handoff limits']['details']['storage_ready'] is False
    return 'H3 receipt only / packed candidate exceeds 16 MiB by %d B'%(packed-(16<<20)),dict(
        receipt=h3,packed_B=packed,excess_B=packed-(16<<20),simultaneous_same_base_overlap_B=collision(low,src),
        kernel_bytes_rechecked=False,real_destinations_known=False,hardware=False)


def decision(results):
    needed=['FD bridge','exit records','H3 capacity','return marker','copy fixtures',
            'Mu routes vs FV','protocol inventory','handoff limits']
    missing=[k for k in needed if results[k]['status']!='PASS']
    if missing:
        raise ValueError('incomplete: '+','.join(missing))
    blockers=[]
    if results['FD bridge']['details']['blocked']['no_grant']=='unknown-target':
        blockers.append('target ownership and tag lifetime')
    if not results['exit records']['details']['hardware_receiver']:
        blockers.append('early external evidence')
    if not results['copy fixtures']['details']['recovery']:
        blockers.append('device recovery')
    os_only=[]
    if results['H3 capacity']['details']['excess_B']>0:
        os_only.append('historical 16 MiB transport insufficient')
    if not results['handoff limits']['details']['storage_ready']:
        os_only.append('storage layout')
    assert len(blockers)==3 and len(os_only)==2
    return 'Expected NO-GO / device and OS remain unverified',dict(
        decision='NO-GO',device_gaps=blockers,additional_os_gaps=os_only)


if __name__=='__main__':
    assert __debug__
    print(json.dumps(emulate(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes(),
                             Path(sys.argv[3]),json.load(sys.stdin))))
