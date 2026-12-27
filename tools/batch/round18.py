"""Offline lifetime and marker regression. No image packaging or device access."""
from pathlib import Path
import hashlib
import json
import struct
import sys

M=1<<20
LOW,HIGH=0xa8000000,0xb8000000
F=0xb6dfe000
END=0xb7fff000
PACKED=39609000
PREFIX=18460672
PINS={15:'bd234b7d9e28a83770b383ca71c7c0e915bef7d8b5dde25b447e31fec7067241',
      16:'6ee9eb9be0443f14efc938bd93e273312a1d812cbdfd6d84ae5a367f91a4acd8',
      18:'3b0220ec6fe10d76fd7976a6de638c4b91da50173f2345160ad24686856acd2a'}


def size(n):
    return (n+4095)&~4095


def conflicts(items):
    pairs=[]
    for i,(name,a,b) in enumerate(items):
        if not LOW<=a<b<=HIGH:
            pairs.append(name+'/bounds')
        for other,c,d in items[:i]:
            if a<d and c<b:
                pairs.append(other+'/'+name)
    return pairs


def geometry():
    # Model the largest historical Image span, a full 2 MiB tree slot,
    # a gap, and both pre- and post-trim input extents. Never assign ownership.
    stages=[]
    for length in (16*M,PACKED):
        for prefix in (0,513,PREFIX):
            for tail in (0,17,4095):
                for tree in (149050,2*M):
                    total=size(length+prefix+tail)
                    for name,end in [('fixed',END),('separate',F-4096)]:
                        start=end-total
                        items=[('image',LOW,LOW+72*M),('tree',F,F+tree),
                               ('input',start,end)]
                        hits=conflicts(items)
                        expect=['tree/input'] if name=='fixed' and start<F+tree else []
                        assert hits==expect,(items,hits)
                        assert start+prefix+length+tail<=end
                        if name=='separate':
                            assert not hits and start>=LOW+72*M
                        stages.append((name,length,prefix,tail,tree,hits,start-LOW-72*M))
    assert conflicts([('tree',F,F+8),('input',F-8,F)])==[]
    assert conflicts([('tree',F,F+8),('input',F-8,F+1)])==['tree/input']
    assert conflicts([('tree',F,HIGH+1)])==['tree/bounds']
    assert conflicts([('input',LOW,LOW)])==['input/bounds']
    assert conflicts([('image',LOW,LOW+72*M),('input',LOW+72*M-1,F)])==['image/input']
    bad=sum(bool(x[5]) for x in stages)
    gap=min(x[6] for x in stages if x[0]=='separate')
    return f'{len(stages)} layouts / {bad} fixed conflicts / 36 separated clear / 5 controls',dict(
        cases=stages,min_image_gap_B=gap,unknown=['physical PC','X0','tags extent','dynamic reservations','write authority'],
        device_ready=False)


def replay(root):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import entry13 as e
    from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
    from unicorn import arm64_const as regs
    base=(root/'stage.dtb').read_bytes()
    tag=b'v11-0123456789ab\0'
    records=[]
    for v,digest in PINS.items():
        template=(root/f'v{v}/probe.bin').read_bytes()
        assert hashlib.sha256(template).hexdigest()==digest
        for mode in ('arch','fixed','separate','erased','early-stop'):
            end=F-4096 if mode=='separate' else END
            start=end-(16*M if mode=='arch' else size(PACKED+PREFIX))
            dt=e.edit(e.fixture(base,start,end),'/',e.KEY,tag)
            assert e.validate(dt) and dt.count(tag)==1
            off=dt.index(tag)-12
            assert struct.unpack_from('>II',dt,off)==(3,17)
            code=bytearray(template)
            p=0x300 if v==18 else 512
            struct.pack_into('<II',code,p,len(dt),off)
            code[p+8:p+40]=dt[off:off+32]
            if v==18:
                code[0x340:]=template[0x280:0x298]
            if mode=='erased':
                dt=bytes(4)+dt[4:]
            overlap=max(0,min(end,F+len(dt))-max(start,F))
            assert bool(overlap)==(mode not in ('arch','separate'))
            u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
            target=LOW+(2 if v==15 else 10)*M
            u.mem_map(LOW,11*M)
            u.mem_write(LOW,bytes(code))
            if v==16:
                data=hashlib.shake_256(b'R18 inert bytes').digest(4*M)
                u.mem_write(LOW+6*M,data)
            u.mem_map(F,size(len(dt)))
            u.mem_write(F,dt)
            u.reg_write(regs.UC_ARM64_REG_X0,F)
            stop=target if mode!='early-stop' else {15:LOW+64,16:LOW+0x15c,18:LOW+0x200}[v]
            u.emu_start(LOW,stop,count=7500000 if v==16 else 700)
            assert u.reg_read(regs.UC_ARM64_REG_PC)==stop
            after=bytes(u.mem_read(F,len(dt)))
            marked=after==dt.replace(tag,b'v'+str(v).encode()+tag[3:])
            assert marked==(mode in ('arch','fixed','separate')),(v,mode)
            assert marked or after==dt
            assert u.reg_read(regs.UC_ARM64_REG_X0)==F
            if stop==target:
                assert all(u.reg_read(getattr(regs,'UC_ARM64_REG_X'+str(i)))==0 for i in (1,2,3))
            if v==16 and mode!='erased':
                assert u.mem_read(LOW+M,4*M)==data
            # A host marker does not establish that the volume survived.
            records.append(dict(probe=v,mode=mode,marked=marked,linux_entry=stop==target,
                                overlap_B=overlap,media_verified=False))
    return records


def run(root,execute):
    rows=json.loads(execute([root/'env/bin/python','-IB',Path(__file__).resolve(),root],capture=True,timeout=90))
    assert len(rows)==15 and sum(x['marked'] and x['overlap_B']>0 for x in rows)==3
    return '15 Unicorn cases / 3 intact markers despite declared overlap',dict(
        cases=rows,linux_executed=False,device=False)


def review(results):
    def data(key):return results[key]['details']
    assert data('copy fixtures')['recovery'] is False
    assert data('Windows parser')['device'] is False
    assert not data('USB snapshot')['early_stage_coverage']
    assert not data('early log inputs')['independent_receiver_verified']
    assert not data('exit records')['hardware_receiver']
    assert data('input lifetime')['early_release_verified'] is False
    assert data('low intervals')['device_ready'] is False
    assert data('trial decision')['decision']=='NO-GO'
    return 'No device clearance / return evidence conditional / recovery unverified',dict(
        uefi='NO-GO',xnu='NO-GO',recovery='unknown',next='pre-DXE observation and actual low-memory evidence')


if __name__=='__main__':
    assert __debug__
    print(json.dumps(replay(Path(sys.argv[1]))))
