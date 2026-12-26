"""Host model only. X0 is a key into a bounded fixture, never a physical pointer."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

F = 0xb6dfe000
PC = 0xa8000000
START, END = 0xb6fff000, 0xb7fff000
KEY = 'oneplus,caihong-v11-probe'
INIT = ('linux,initrd-start', 'linux,initrd-end')
lib = c.CDLL('libfdt.so.1')
lib.fdt_check_full.argtypes = (c.c_void_p, c.c_size_t)
lib.fdt_getprop.restype = c.c_void_p
lib.fdt_getprop.argtypes = (c.c_void_p, c.c_int, c.c_char_p, c.POINTER(c.c_int))


def validate(data):
    return (40 <= len(data) <= 2**21 and
            struct.unpack_from('>I', data, 4)[0] == len(data) and
            lib.fdt_check_full(data, len(data)) == 0)


def get(data, node, key):
    length = c.c_int()
    addr = lib.fdt_getprop(data, node, key.encode(), c.byref(length))
    if addr is None:
        assert length.value == -1
        return None
    return c.string_at(addr, length.value)


def inspect(pc, x0, mapped):
    # Only the supplied host mapping provides the independent readable bound.
    data = mapped.get(x0)
    if data is None or x0 % 8 or not 0 < x0 < 2**64 or len(data) >= 2**64-x0:
        return 'pointer'
    if not validate(data):
        return 'structure'
    node = lib.fdt_path_offset(data, b'/chosen')
    if node < 0:
        return 'missing'
    a, b = [get(data, node, k) for k in INIT]
    if a is None or b is None:
        return 'missing'
    if len(a) not in (4, 8) or len(a) != len(b):
        return 'width'
    lo, hi = (int.from_bytes(v, 'big') for v in (a, b))
    if not lo or hi <= lo:
        return 'order'
    # Model R12 code and its contiguous synthetic source, not the V18 layout.
    size = 464 + (4 << 20)
    if not 0 < pc < 2**64-size or pc % 4:
        return 'pc'
    spans = [(x0, x0+len(data)), (lo, hi), (pc, pc+size), (0xa7100000, 0xa7500000)]
    for i, (start, end) in enumerate(spans):
        if any(start < y and x < end for x, y in spans[:i]):
            return 'overlap'
    return lo, hi  # No authorization to copy.


def edit(data, path, name, value):
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp)/'test.dtb'
        file.write_bytes(data)
        subprocess.run(['fdtput','-p','-t','bx',str(file),path,name,
                        *(format(x,'x') for x in value)], check=True)
        return file.read_bytes()


def fixture(data, lo=START, hi=END, width=8):
    for k, v in zip(INIT, (lo, hi)):
        data = edit(data, '/chosen', k, v.to_bytes(width, 'big'))
    return data


def inputs(data):
    assert validate(data)
    original = inspect(PC, F, {F:data})
    for key in INIT:
        node = lib.fdt_path_offset(data, b'/chosen')
        if node >= 0 and get(data,node,key) is not None:
            with tempfile.TemporaryDirectory() as tmp:
                file = Path(tmp)/'test.dtb'
                file.write_bytes(data)
                subprocess.run(['fdtput','-d',str(file),'/chosen',key],check=True)
                data = file.read_bytes()
    good = fixture(data)
    malformed = bytearray(good)
    struct.pack_into('>I',malformed,8,len(good)+8)
    cases = {}
    def test(name, tree, want, pc=PC, x0=F, mapped=None):
        actual = inspect(pc,x0,{x0:tree} if mapped is None else mapped)
        assert actual == want, (name,actual,want)
        cases[name] = actual
    test('absent',data,'missing')
    test('partial',edit(data,'/chosen',INIT[0],START.to_bytes(8,'big')),'missing')
    test('32',fixture(data,width=4),(START,END))
    test('64',good,(START,END))
    test('high',fixture(data,2**33,2**33+4096),(2**33,2**33+4096))
    for w in [3,4,9]:
        test('width'+str(w),edit(good,'/chosen',INIT[0],bytes(w)),'width')
    test('unmapped',good,'pointer',mapped={})
    test('unaligned',good,'pointer',x0=F+1)
    test('wrap',good,'pointer',x0=2**64-8)
    test('pc-wrap',good,'pc',pc=2**64-4)
    test('short',good[:-1],'structure')
    test('offset',bytes(malformed),'structure')
    test('magic',bytes(4)+good[4:],'structure')
    for lo,hi in [(END,START),(START,START),(0,END)]:
        test('bad'+str(lo),fixture(data,lo,hi),'order')
    test('old-pc',good,'overlap',pc=0xa7108000)
    test('old-dtb',fixture(data,0xa8100000,0xa9100000),'overlap',pc=0xac800000,x0=0xa9000000)
    test('target',good,'overlap',x0=0xa7100000)
    test('source',good,'overlap',pc=START)
    return dict(cases=cases, original=original, copy_authorized=False, hardware=False)


def replay(data, path):
    from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_MEM_WRITE
    from unicorn import arm64_const as reg
    template = path.read_bytes()
    assert hashlib.sha256(template).hexdigest() == '3b0220ec6fe10d76fd7976a6de638c4b91da50173f2345160ad24686856acd2a'
    results = {}
    for name in ('standard','poison','stale','wrong-run','slot','interrupted','moved'):
        tag = b'v11-0123456789ab\0'
        final = b'v18'+tag[3:]
        before = edit(fixture(data),'/',KEY,tag)
        assert validate(before) and get(before,0,KEY)==tag and before.count(tag)==1
        off = before.index(tag)-12
        assert struct.unpack_from('>II',before,off)==(3,17)
        src = bytearray(template)
        struct.pack_into('<II',src,0x300,len(before),off)
        src[0x308:0x328] = before[off:off+32]
        src[0x340:] = template[0x280:0x298]
        if name=='stale':
            before = before.replace(tag,final)
        if name=='wrong-run':
            before = before.replace(tag,b'v11-0123456789ac\0')
        pc = PC + (4096 if name=='moved' else 0)
        u = Uc(UC_ARCH_ARM64,UC_MODE_ARM)
        for p in (pc,pc+0x100000,pc+0x108000,pc+0xa00000):
            u.mem_map(p,4096)
        u.mem_map(F,(len(before)+4095)&~4095)
        u.mem_write(F,before)
        u.mem_write(pc,bytes(src))
        if name=='slot':
            u.mem_write(pc+0x108e58,b'x')
        writes=[]
        def record(uc,access,addr,size,value,ctx):
            writes.append((addr,size))
        u.hook_add(UC_HOOK_MEM_WRITE,record)
        regs = [getattr(reg,'UC_ARM64_REG_X'+str(i)) for i in range(10)]
        u.reg_write(regs[0],F)
        if name=='poison':
            for r in regs[4:]:
                u.reg_write(r,2**64-1)
        stop = pc+(0x200 if name=='interrupted' else 0xa00000)
        u.emu_start(pc,stop,count=600)
        assert u.reg_read(reg.UC_ARM64_REG_PC)==stop
        returned = stop==pc+0xa00000
        if returned:
            assert [u.reg_read(r) for r in regs[:4]]==[F,0,0,0]
        after = bytes(u.mem_read(F,len(before)))
        assert validate(after)
        changed = returned and get(before,0,KEY)==tag and get(after,0,KEY)==final
        assert changed == (name in ('standard','poison')),name
        assert after==(before.replace(tag,final) if changed else before)
        assert [(a,n) for a,n in writes if F<=a<F+len(before)]==([(F+off+14,1)] if changed else [])
        results[name]=dict(at_linux_entry=returned,fresh_transition=changed)
    return dict(cases=results,linux_executed=False,hardware=False)


if __name__ == '__main__':
    assert __debug__
    data = Path(sys.argv[2]).read_bytes()
    print(json.dumps(inputs(data) if sys.argv[1]=='inputs' else replay(data,Path(sys.argv[3]))))
