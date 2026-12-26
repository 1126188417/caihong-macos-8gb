// Offline fragment. No kernel header, stack, firmware branch or return ABI.
.text
start:
    adr x10, start
    adr x11, payload
    mov x12, #0x400000
    mov x13, #0xa7100000
    mov x14, #0xa7500000
    mov x19, #1
    adds x15, x11, x12
    b.cs stop
    cmp x10, x14
    b.hs checked
    cmp x13, x15
    b.lo stop
checked:
    mov x19, #2
stop:
    b stop
.balign 16
payload:
