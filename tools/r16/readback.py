"""Compare the entire H3 FAT and the kernel extracted from the driver output."""
import hashlib, os, subprocess, sys
from pathlib import Path

def sha(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def overlap(a,b):
    return max(0,min(a[1],b[1])-max(a[0],b[0]))

def layout(size,scratch,kernel):
    # Compare intervals only. These are not suggested device load addresses.
    end=0xb7fff000
    win=(0xa8000000,0xb8000000)
    tree=(0xb6dfe000,0xb6dfe000+149050)
    gaps=[]
    for pre in (0,513,18460672):
        length=(size+pre+4095)//4096*4096
        old=(end-length,end)
        lower=(tree[0]-length,tree[0])
        src=(win[0],win[0]+4194768)
        file=(win[0],win[0]+kernel)
        assert overlap(old,tree)==149050
        assert overlap(file,src)>0 # prohibit simultaneous use at the same base
        assert not overlap(lower,tree) and not overlap(lower,file)
        assert lower[0]>=win[0] and tree[1]<=win[1]
        gaps.append(lower[0]-file[1]-(1<<20)-scratch)
    assert min(gaps)>0
    return min(gaps)

def main():
    assert __debug__
    packed,fat,kernel,where=map(Path,sys.argv[1:5])
    digest=sys.argv[5]
    assert sha(kernel)==digest and fat.stat().st_size==256<<20
    src_hash=sha(packed)
    output=where/'reader-fat.bin'
    back=where/'reader-kernel.bin'
    assert not output.exists() and not back.exists()
    reader=Path(os.environ['RUNNER_TEMP'])/'r16/reader'
    counts=subprocess.check_output([reader,packed,fat,output],text=True,timeout=150)
    chunks,scratch,calls=map(int,counts.split())
    assert chunks==256 and calls==766 and 0<scratch<1<<20
    assert sha(output)==sha(fat) and sha(packed)==src_hash
    subprocess.run(['mcopy','-i',output,'::/EFI/UniXNU/Payloads/kernel.macho',back],
        check=True,timeout=90,env=dict(os.environ,MTOOLS_SKIP_CHECK='1'))
    assert sha(back)==digest==sha(kernel)
    gap=layout(packed.stat().st_size,scratch,kernel.stat().st_size)
    lines=['R16 PASS driver: 256 chunks, 255 boundaries, 766 decodes, FAT and kernel match',
           f'R16 kernel_bytes={kernel.stat().st_size} sha256={digest}',
           f'R16 packed_bytes={packed.stat().st_size} scratch_B={scratch} model_gap_B={gap}',
           'R16 fixed end conflicts 3/3, alternative interval arithmetic only, hardware NO-GO']
    print(*lines,sep='\n',flush=True)
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
        for line in lines: print('- '+line,file=f)
if __name__=='__main__':
    main()
