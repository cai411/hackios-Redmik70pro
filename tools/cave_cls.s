// Probe at BoardServices+0x8c (0x18fe6e454): dump receiver, its isa, and [receiver+8] as hex.
// Receiver lives at [x29-0x290].  Site is `ldr x25,[x19,#8]`; this cave re-executes it.
    .section __TEXT,__text
    .globl _main
_main:
    sub sp, sp, #0xa0
    stp x9, x10, [sp, #0x00]
    stp x11, x12, [sp, #0x10]
    stp x13, x14, [sp, #0x20]
    stp x15, x16, [sp, #0x30]
    stp x19, x30, [sp, #0x40]

    movz x16, #5
    adr x0, path
    movz x1, #1
    movz x2, #0
    svc #0x80
    cmp x0, #0
    b.ge 1f
    movz x0, #2
1:  str x0, [sp, #0x48]

    mov x15, x29
    sub x15, x15, #0x290

    ldr x9, [x15]
    bl hexw
    adr x1, m0
    movz x2, #6
    bl wr
    add x1, sp, #0x60
    movz x2, #16
    bl wr

    ldr x9, [x15]
    cbz x9, 2f
    ldr x9, [x9]
2:  bl hexw
    adr x1, m1
    movz x2, #6
    bl wr
    add x1, sp, #0x60
    movz x2, #16
    bl wr

    ldr x9, [x15]
    cbz x9, 3f
    ldr x9, [x9, #8]
3:  bl hexw
    adr x1, m2
    movz x2, #6
    bl wr
    add x1, sp, #0x60
    movz x2, #16
    bl wr

    adr x1, me
    movz x2, #6
    bl wr

    ldr x0, [sp, #0x48]
    movz x16, #6
    svc #0x80

    ldp x19, x30, [sp, #0x40]
    ldp x15, x16, [sp, #0x30]
    ldp x13, x14, [sp, #0x20]
    ldp x11, x12, [sp, #0x10]
    ldp x9, x10, [sp, #0x00]
    add sp, sp, #0xa0
    ldr x25, [x19, #8]
    nop

hexw:
    str x30, [sp, #0x58]
    movz x14, #16
    movz x11, #0
    add x13, sp, #0x60
4:  lsr x12, x9, #60
    cmp x12, #10
    b.lo 5f
    add x12, x12, #0x57
    b 6f
5:  add x12, x12, #0x30
6:  strb w12, [x13, x11]
    lsl x9, x9, #4
    add x11, x11, #1
    cmp x11, x14
    b.ne 4b
    ldr x30, [sp, #0x58]
    ret

wr:
    str x30, [sp, #0x50]
    ldr x0, [sp, #0x48]
    movz x16, #4
    svc #0x80
    ldr x30, [sp, #0x50]
    ret

path:  .asciz "/dev/console"
m0:    .ascii "\n<V0>\n"
m1:    .ascii "\n<V1>\n"
m2:    .ascii "\n<V2>\n"
me:    .ascii "\n<VE>\n"
