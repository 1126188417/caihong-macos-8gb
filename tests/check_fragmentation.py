"""Offline experiment only. Run with python3 tests/check_fragmentation.py PATH_TO_UNIXNU.
Uses check_window.py from the same directory. No physical allocations or device images.
The DRAM envelope stays fixed. Only the modeled managed window changes. The cases
represent synthetic 4 KiB firmware reservations, not a distribution of actual maps.
"""
import ctypes as ct
from pathlib import Path
from random import Random
import struct
import subprocess
import sys
import tempfile
from check_window import HOST, checked

M = 1 << 20
LO, HI = 0x880000000, 0xa00000000
BANKS = [(0, 759), (768, 863), (1024, 6144)]
# PREFIX + USED from actions/runs/50568092263. Second case adds a size budget only.
LAYOUTS = [16793600 + 142802944, 16793600 + 360906752]
WINDOWS = [6144, 5632, 5120, 4608, 4096]

WRAPPER = r"""
int model(const void *map, UINTN bytes, UINT64 image, UINT64 win, UINT64 *out){
    UINT64 usable=0, excluded=0, external=0;
    UINT8 outside[1024];
    UINT64 head=image+DARWIN_WINDOW_RESERVE(win);
    UINT64 addr=DarwinWindowStart(map,bytes,48,32*MiB,0,head,win,MAX_UINT64,0,&usable);
    if(!addr) return -1;
    if(DarwinRunEnd(map,bytes,48,TRUE,addr,addr+head)!=addr+head) return -2;
    out[0]=addr;
    out[1]=head;
    out[2]=DarwinWindowExclusions(map,bytes,48,addr,win,(UINT8*)(out+3),64,&excluded);
    if(usable+excluded!=win) return -3;
    DarwinOutsideRanges(map,bytes,48,addr,win,16384,16384,outside,64,&external);
    return 0;
}
"""


def maps():
    for a,b in BANKS:
        for i in range(a,b):
            yield 'single', [i]
    rng = Random(10240)
    for _ in range(2048):
        yield 'multi', sorted(rng.sample(range(6144),8))


def regions(pins):
    for a,b in BANKS:
        current=LO+a*M
        for pos in pins:
            if a<=pos<b:
                x=LO+pos*M
                if current<x:
                    yield 7,current,x
                yield 4,x,x+4096
                current=x+4096
        yield 7,current,LO+b*M


def test(fn, spans, image, size):
    data=b''.join(struct.pack('<I4xQQQQ8x',kind,a,0,(b-a)//4096,0) for kind,a,b in spans)
    out=(ct.c_uint64*131)()
    rc=fn(data,len(data),image,size,out)
    if rc==-1:
        return False
    if rc or out[2]>64:
        raise ValueError(f'loader model error {rc}')
    start,head,count=out[:3]
    end=start+size
    # Independent interval complement. Round the first excluded byte down to a 16 KiB page.
    gaps=[]
    cursor=start
    for kind,a,b in spans:
        if kind!=7 or b<=start or a>=end:
            continue
        if a>cursor:
            gaps.append((cursor,a-cursor))
        cursor=min(b,end)
    if cursor<end:
        gaps.append((cursor,end-cursor))
    if gaps!=[(out[3+2*i],out[4+2*i]) for i in range(count)]:
        raise ValueError('exclusion mismatch')
    return (LO<=start and end<=HI and not (start % (32*M)) and
            all((a & ~16383)>=start+head for a,_ in gaps))


def main(root):
    prelude, separator, rest=HOST.partition('static const uint64_t gPhysBase')
    if not separator:
        raise ValueError('host fixture changed')
    accessors=rest[rest.index('static UINT64 ReadUnaligned64'):rest.index('static int SecureDTLookupEntry')]
    header=checked(root/'drivers/DarwinBoot/DarwinBootPkg/Driver/MemoryWindow.h',
                   '833d60623dfe9c4ecd09fcb2653a7b68c64b4787f0a45e2a6b9526ce2b5046da')
    with tempfile.TemporaryDirectory() as td:
        source,lib=Path(td)/'model.c',Path(td)/'model.so'
        source.write_text('\n'.join([prelude,accessors,header,WRAPPER]))
        subprocess.run(['cc','-O2','-std=c11','-Wall','-Werror','-fPIC',
                        '-dynamiclib' if sys.platform=='darwin' else '-shared',source,'-o',lib],check=True)
        fn=ct.CDLL(str(lib)).model
        fn.argtypes=[ct.c_char_p,ct.c_size_t,ct.c_uint64,ct.c_uint64,ct.POINTER(ct.c_uint64)]
        fn.restype=ct.c_int
        if any(test(fn,[],image,size*M) for size in WINDOWS for image in LAYOUTS):
            raise ValueError('empty map accepted')
        for image in LAYOUTS:
            for mode in ('single','multi'):
                rejected=[0]*len(WINDOWS)
                choices={size:0 for size in WINDOWS+[0]}
                for tag,pins in maps():
                    if tag!=mode:
                        continue
                    spans=list(regions(pins))
                    ok=[test(fn,spans,image,size*M) for size in WINDOWS]
                    for i,fit in enumerate(ok):
                        rejected[i]+=int(not fit)
                    # Decision only. Zero means stop. No boot parameters are emitted.
                    choices[next((size for size,fit in zip(WINDOWS,ok) if fit),0)]+=1
                if sum(choices.values()) != (5974 if mode=='single' else 2048):
                    raise ValueError('unexpected case count')
                print(image,mode,'rejected by size',rejected,'largest fitting MiB (0=stop)',choices)


if __name__=='__main__':
    main(Path(sys.argv[1]))
