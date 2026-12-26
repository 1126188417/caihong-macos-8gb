"""Review a pinned historical public artifact without extracting or creating boot media."""
import hashlib
import json
import struct
import sys
import tomllib
import zipfile
import zlib
from pathlib import Path

ZIP='2cdb12721f9ee8795e12c6f72021b17b536ecb3a217fe2cf3081006fe2d5edc6'
DTB='0938ffec2c5b871dbc80515a05cdbad36a7644e58ac58a8876b31972eb61076f'


def overlap(a,n,b,m):
    if min(a,b,n,m)<0 or max(a+n,b+m)>1<<64:
        raise ValueError('invalid span')
    return max(0,min(a+n,b+m)-max(a,b))


def read_menu(data):
    # Specific archived FAT16, not a general-purpose disk reader.
    assert struct.unpack_from('<HBHBHHBH',data,11)==(512,1,1,2,512,32768,248,127)
    assert len(data)==16777216 and data[510:512]==b'\x55\xaa'
    base=(1+2*127)*512
    entries=data[base:base+512*32]
    for label in (b'EFI        ', b'UNIXNU     ', b'UNIXNU~1TOM'):
        item,=[entries[i:i+32] for i in range(0,len(entries),32) if entries[i:i+11]==label]
        cluster,size=struct.unpack_from('<HI',item,26)
        assert 2<=cluster<32768 and size<=512
        assert struct.unpack_from('<H',data,512+cluster*2)[0]>=0xfff8
        pos=base+512*(32+cluster-2)
        entries=data[pos:pos+512]
    cfg=tomllib.loads(entries[:size].decode())
    assert [x['action'] for x in cfg['entry']]==['reset','tools']
    assert cfg['boot']['timeout']==60 and cfg['boot']['default']=='reset'
    return ['reset','tools']


def audit(path):
    assert __debug__
    with path.open('rb') as file:
        assert hashlib.file_digest(file,'sha256').hexdigest()==ZIP
    def sha(x):return hashlib.sha256(x).hexdigest()
    with zipfile.ZipFile(path) as z:
        assert len(z.namelist())==10 and z.testzip() is None
        report=json.loads(z.read('build-report.json'))
        dt=z.read('caihong.dtb');shim=z.read('offline-shim.bin');rd=z.read('payload-menu.img')
        assert sha(dt)==report['dtb_sha256']==DTB
        assert struct.unpack_from('>II',dt)==(0xd00dfeed,len(dt))
        assert sha(shim)==report['shim_sha256'] and len(shim)==112 and shim[56:60]==b'ARMd'
        assert struct.unpack_from('<QQ',shim,8)==(0xa7100000,4194304+112)
        assert struct.unpack_from('<I',shim,4)[0]==0x1400000f
        from lifetimes import archive_evidence
        lifetimes={}
        out={}
        for meta in report['images']:
            name=meta['file'];raw=z.read(name);ver=meta['header_version']
            assert raw[:8]==b'ANDROID!' and len(raw)==meta['bytes'] and sha(raw)==meta['sha256']
            assert struct.unpack_from('<I',raw,40)[0]==ver
            k=struct.unpack_from('<I',raw,8)[0];rs=4096+((k+4095)//4096)*4096
            fd=z.read('SILICIUM_UEFI-'+('interactive' if 'interactive' in name else 'reset-probe')+'.fd')
            assert len(fd)==4194304 and sha(fd)==report['interactive_fd' if 'interactive' in name else 'reset_probe_fd']['fd_sha256']
            assert struct.unpack_from('<I',fd)[0]>>26==5 and fd[40:44]==b'_FVH'
            stream=zlib.decompressobj(31)
            assert stream.decompress(raw[4096:4096+k])==shim+fd and stream.eof and stream.unused_data==dt
            assert raw[rs:rs+len(rd)]==rd
            row=dict(sha256=sha(raw),bytes=len(raw),fd_sha256=sha(fd),kernel_blob=k)
            if ver==2:
                ka,rn,ra=struct.unpack_from('<III',raw,12)
                tags,page=struct.unpack_from('<II',raw,32)
                size,da=struct.unpack_from('<IQ',raw,1648)
                assert page==4096 and rn==len(rd) and size==len(dt) and raw[rs+rn:rs+rn+size]==dt
                assert overlap(ra,rn,da,size)==size and ra<=tags<ra+rn
                lifetimes[name]=archive_evidence(k,ka,ra,da,raw,rd,dt,shim,fd)
                row.update(declared_kernel=ka,initrd=ra,tags=tags,dtb=da,overlap_bytes=size,
                           reserved_intersection=overlap(ka,len(fd)+len(shim),0xa7500000,0x100000))
            else:
                assert ver==4 and struct.unpack_from('<I',raw,12)[0]==len(rd)
                row.update(vendor_dependency='UNKNOWN')
            out[name]=row
        assert len(out)==4 and len(lifetimes)==2
        return dict(v2_lifetimes=lifetimes,files=out,shim_sha256=sha(shim),dtb_bytes=len(dt),dtb_sha256=sha(dt),
                    menu=read_menu(rd),physical_placement='UNKNOWN',eligible=False)


def check(root,results):
    assert overlap(4,5,9,8)==0 and overlap(4,6,9,8)==1
    assert overlap(9,8,4,24)==8
    dt=(root/'stage.dtb').read_bytes()
    assert hashlib.sha256(dt).hexdigest()==DTB
    gap=overlap(0xa8100000,16<<20,0xa9000000,len(dt))
    assert gap==len(dt)==146707
    assert overlap(0xa7108000,4194304+112,0xa7500000,0x100000)==32880
    d=results['UFS rejection']['details']
    assert d['disk_last']==61305855 and d['data_last']>d['disk_last']
    budget=(61305850-3769068+1)*4096
    assert budget>d['minimum_B'] and d['direct_ufs_eligible'] is False
    return 'Historical v2 declared DTB inside initrd / future userdata capacity only',dict(
        declared_overlap_B=gap,userdata_B=budget,placement_observed=False,boot_ready=False,
        direct_ufs=False,layout_approved=False)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:raise SystemExit('ram_review.py ARCHIVED_ZIP')
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
