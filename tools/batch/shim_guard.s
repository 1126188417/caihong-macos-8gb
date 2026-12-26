// Unicorn ONLY. No kernel header, board ABI, cache maintenance or firmware jump.
// x0..x9 = FDT/bytes, initrd/bytes, tags/bytes, output base/end, source span,
// synthetic fixture flag. None of x1..x9 is assumed to exist at a device entry.
// x19 = reason at stop. All intervals are half-open.
.text
.macro disjoint a, ae, b, be
    cmp \a, \be
    b.hs 1f
    cmp \b, \ae
    b.lo stop
1:
.endm
start:
    adr x10, start
    adr x11, payload
    mov x12, #0x400000
    mov x13, #0xa7100000
    mov x14, #0xa7500000
    mov x19, #1
    adds x15, x11, x12
    b.cs stop
    disjoint x10,x15,x13,x14

    mov x19, #2
    cbz x0, stop
    cbz x2, stop
    cbz x4, stop
    tst x0, #7
    b.ne stop
    cmp x1, #40
    b.lo stop
    cmp x1, #0x200000
    b.hi stop
    mov x16, #0x1000000
    cmp x3, x16
    b.ne stop
    cmp x5, #64
    b.ne stop
    cmp x6, x13
    b.ne stop
    cmp x7, x14
    b.ne stop
    sub x16, x15, x10
    cmp x8, x16
    b.ne stop
    cmp x9, #1
    b.ne stop
    adds x20, x0, x1
    b.cs stop
    adds x21, x2, x3
    b.cs stop
    adds x22, x4, x5
    b.cs stop

    mov x19, #3
    mov x16, #0xa7600000
    disjoint x10,x15,x14,x16
    disjoint x0,x20,x14,x16
    disjoint x2,x21,x14,x16
    disjoint x4,x22,x14,x16

    mov x19, #4
    disjoint x0,x20,x13,x14
    disjoint x2,x21,x13,x14
    disjoint x4,x22,x13,x14

    mov x19, #5
    disjoint x0,x20,x10,x15
    disjoint x2,x21,x10,x15
    disjoint x4,x22,x10,x15

    mov x19, #6
    disjoint x0,x20,x2,x21
    disjoint x0,x20,x4,x22
    disjoint x2,x21,x4,x22

    // Only read the mapped fixture header. No structural validation here.
    mov x19, #7
    ldp w16,w17,[x0]
    rev w16,w16
    rev w17,w17
    movz w23,#0xfeed
    movk w23,#0xd00d,lsl #16
    cmp w16,w23
    b.ne stop
    cmp x17,x1
    b.ne stop

copy:
    ldp x16,x17,[x11],#16
    stp x16,x17,[x13],#16
    subs x12,x12,#16
    b.ne copy
    mov x19,#8
stop:
    b stop
.balign 16
payload:
