"""Run isolated AArch64 copy fragments only. No firmware entry or board I/O."""
import hashlib
import json
from pathlib import Path
import sys

from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_MEM_WRITE, UC_HOOK_CODE, UC_HOOK_MEM_READ
from unicorn import arm64_const as arm

BASE, SIZE = 0xa7100000, 0x400000
LIMIT = BASE + SIZE
HPC = 0xa7108000
TEST_PC = 0x40000000  # emulator only
PIN = 'edf849b076d3ead454dd98e692cc6fb1e17c478ebe15dc131ce10fc8528d0f36'
DATA = hashlib.shake_256(b'offline test bytes').digest(SIZE)


def reg(i):
    return getattr(arm, f'UC_ARM64_REG_X{i}')


def machine(code, pc):
    u = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    # Merge page ownership for deliberately colliding fixtures.
    lo = pc & ~4095
    end = (pc + len(code) + SIZE + 4095) & ~4095
    if lo < LIMIT and BASE < end:
        u.mem_map(min(lo, BASE), max(end, LIMIT) - min(lo, BASE))
    else:
        u.mem_map(lo, end-lo)
        u.mem_map(BASE, SIZE)
    u.mem_write(pc, code)
    u.mem_write(pc + len(code), DATA)
    return u


def control(code):
    assert hashlib.sha256(code).hexdigest() == PIN
    u = machine(code, HPC)
    # Never execute changed instructions. Intercept BEFORE live-code store 2054.
    def before(cpu, addr, size, user):
        if cpu.reg_read(reg(5)) == HPC + 0x50:
            cpu.emu_stop()
    u.hook_add(UC_HOOK_CODE, before, begin=HPC+0x58, end=HPC+0x58)
    u.emu_start(HPC, HPC+len(code), count=10000)
    assert u.reg_read(arm.UC_ARM64_REG_PC) == HPC+0x58
    n = u.reg_read(reg(5)) - BASE
    assert n == 2053*16 and u.mem_read(BASE, n) == DATA[:n]
    assert u.mem_read(HPC+0x50, 32) == code[80:112]
    assert u.reg_read(reg(4)) == HPC+112+n+16
    return n


def partial_control(code, dt):
    # The uploaded draft stops with 2 even on a clean input. No success path.
    u = machine(code, TEST_PC)
    u.mem_map(0x20000000, (len(dt)+4095) & ~4095)
    u.mem_write(0x20000000, dt)
    for i, value in enumerate([0x20000000, len(dt), 0x30000000, 1<<24, 0x50000000,
                               64, BASE, LIMIT, SIZE+len(code), 1]):
        u.reg_write(reg(i), value)
    def unexpected(*args):
        raise AssertionError("draft unexpectedly wrote data")
    u.hook_add(UC_HOOK_MEM_WRITE, unexpected)
    u.emu_start(TEST_PC, TEST_PC+len(code), count=100)
    pc = u.reg_read(arm.UC_ARM64_REG_PC)
    assert u.reg_read(reg(19))==2 and u.mem_read(pc,4)==bytes.fromhex("00000014")


def check(code, dt):
    assert hashlib.sha256(dt).hexdigest() == '0938ffec2c5b871dbc80515a05cdbad36a7644e58ac58a8876b31972eb61076f'
    span = len(code) + SIZE
    tree = 0x20000000
    rd = 0x30000000
    tags = 0x50000000
    top = 1 << 64
    cases = {}

    def trial(label, expect, pc=TEST_PC, changes=None, header=dt):
        u = machine(code, pc)
        inputs = [tree, len(dt), rd, 1 << 24, tags, 64, BASE, LIMIT, span, 1]
        for i, value in (changes or {}).items():
            inputs[i] = value
        for i, value in enumerate(inputs):
            u.reg_write(reg(i), value)
        # Only the fixed test FDT is readable. No target physical mapping.
        u.mem_map(tree, (len(dt)+4095) & ~4095)
        u.mem_write(tree, header)
        written = 0

        def watch(cpu, access, addr, size, value, data):
            nonlocal written
            assert expect == 8 and addr == BASE+written and addr+size <= LIMIT, label
            written += size
        def read(cpu, access, addr, size, value, data):
            if tree <= addr and addr+size <= tree+8:
                assert expect in (7,8), label
            else:
                assert expect==8 and pc+len(code)<=addr and addr+size<=pc+span, label
        u.hook_add(UC_HOOK_MEM_READ, read)
        u.hook_add(UC_HOOK_MEM_WRITE, watch)
        u.emu_start(pc, pc+len(code), count=1100000 if expect == 8 else 400)
        here = u.reg_read(arm.UC_ARM64_REG_PC)
        actual = u.reg_read(reg(19))
        assert actual == expect, (label, actual, expect)
        assert pc <= here < pc+len(code) and u.mem_read(here,4) == b'\0\0\0\x14', label
        assert u.reg_read(reg(0)) == inputs[0] and u.mem_read(pc,len(code)) == code
        assert written == (SIZE if expect == 8 else 0)
        if written:
            assert u.mem_read(BASE,SIZE) == DATA == u.mem_read(pc+len(code), SIZE)
            assert u.mem_read(tree,len(dt)) == dt
        cases[label] = actual

    trial('historical PC', 1, HPC)
    trial('self only', 1, LIMIT-16)
    trial('lower overlapping source', 1, BASE-span+16)
    trial('equal source refused', 1, BASE-len(code))
    trial('touching source', 8, BASE-span)
    trial('synthetic clear', 8)
    trial('reserved input', 3, LIMIT)
    trial('reserved FDT', 3, changes={0: LIMIT})
    trial('FD over FDT', 4, changes={0: BASE})
    trial('FD over initrd', 4, changes={2: BASE-(1 << 24)+1})
    trial('FD over tags', 4, changes={4: BASE-63})
    trial('tags adjacent', 8, changes={4: BASE-64})
    trial('tags over code', 5, changes={4: TEST_PC})
    trial('FDT over source', 5, changes={0: TEST_PC+len(code)})
    trial('v2 data declarations', 6, changes={0: 0xa9000000, 2: 0xa8100000, 4: 0xa8f00000})
    trial('FDT crosses initrd by byte', 6, changes={2: tree+len(dt)-1})
    trial('FDT adjacent to initrd', 8, changes={2: tree+len(dt)})
    trial('tags in initrd', 6, changes={4: rd+32})
    trial('tags in FDT', 6, changes={4: tree+8})
    trial('bad magic', 7, header=bytes(4)+dt[4:])
    trial('bad totalsize', 7, header=dt[:4]+bytes(4)+dt[8:])
    for i in range(10):
        trial(f'missing x{i}', 2, changes={i: 0})
    for i in (0, 2, 4):
        trial(f'wrap x{i}', 2, changes={i: top-16})
    trial('short output grant', 2, changes={7: LIMIT-1})
    trial('short source', 2, changes={8: span-1})
    trial('short header', 2, changes={1: 39})
    trial('short ramdisk', 2, changes={3: (1 << 24)-1})
    trial('unaligned tree', 2, changes={0: tree+1})
    trial('wrong nonzero flag', 2, changes={9: 2})
    trial('wrong output base', 2, changes={6: BASE+16})
    trial('oversized tree', 2, changes={1: 0x200001})
    trial('oversized source', 2, changes={8: span+16})
    trial('short tags', 2, changes={5: 63})
    trial('reserved tags', 3, changes={4: LIMIT})
    trial('reserved initrd', 3, changes={2: LIMIT})
    trial('source after reserve', 8, pc=LIMIT+0x100000)
    trial('initrd over source', 5, changes={2: TEST_PC+len(code)})
    trial('initrd ends at output', 8, changes={2: BASE-(1<<24)})
    trial('tags touch source', 8, changes={4: TEST_PC-64})
    return cases


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    original, candidate, tree, draft = [Path(p).read_bytes() for p in sys.argv[1:]]
    n = control(original)
    partial_control(draft, tree)
    cases = check(candidate, tree)
    assert set(cases.values())==set(range(1,9)) and list(cases.values()).count(8)==7
    print(json.dumps(dict(control_bytes_before_hook=n, candidate_bytes=len(candidate),
                          candidate_sha256=hashlib.sha256(candidate).hexdigest(), cases=cases,
                          draft_clean_status=2, synthetic=True, firmware_entered=False, boot_ready=False)))
