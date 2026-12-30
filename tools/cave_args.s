// Probe at BoardServices function ENTRY (site 0x18fe6e3cc = `stp x28,x27,[sp,#-0x60]!`).
// Dumps x0..x3 as hex, then replays the displaced store-pair and resumes at 0x18fe6e3d0.
    .section __TEXT,__text
    .globl _main
_main:
    sub sp, sp, #0xc0
    stp x0, x1, [sp, #0x00]
    stp x2, x3, [sp, #0x10]
    stp x4, x5, [sp, #0x20]
    stp x6, x7, [sp, #0x30]
    stp x8, x9, [sp, #0x40]
    stp x10, x11, [sp, #0x50]
    stp x12, x13, [sp, #0x60]
    stp x14, x15, [sp, #0x70]
    stp x16, x19, [sp, #0x80]
    str x30, [sp, #0x90]

    movz x16, #5
    adr x0, path
    movz x1, #1
    movz x2, #0
    svc #0x80
    cmp x0, #0
    b.ge 1f
    movz x0, #2
1:  str x0, [sp, #0x98]

    ldr x9, [sp, #0x00]
    bl emit0
    ldr x9, [sp, #0x08]
    bl emit1
    ldr x9, [sp, #0x10]
    bl emit2
    ldr x9, [sp, #0x18]
    bl emit3

    adr x1, me
    movz x2, #6
    bl wr

    ldr x0, [sp, #0x98]
    movz x16, #6
    svc #0x80

    ldp x16, x19, [sp, #0x80]
    ldp x14, x15, [sp, #0x70]
    ldp x12, x13, [sp, #0x60]
    ldp x10, x11, [sp, #0x50]
    ldp x8, x9, [sp, #0x40]
    ldp x6, x7, [sp, #0x30]
    ldp x4, x5, [sp, #0x20]
    ldp x2, x3, [sp, #0x10]
    ldp x0, x1, [sp, #0x00]
    ldr x30, [sp, #0x90]
    add sp, sp, #0xc0
    stp x28, x27, [sp, #-0x60]!
    nop

emit0:
    bl hexw
    adr x1, m0
    b emitw
emit1:
    bl hexw
    adr x1, m1
    b emitw
emit2:
    bl hexw
    adr x1, m2
    b emitw
emit3:
    bl hexw
    adr x1, m3
emitw:
    movz x2, #6
    bl wr
    add x1, sp, #0xa0
    movz x2, #16
    b wr

hexw:
    str x30, [sp, #0xb0]
    movz x14, #16
    movz x11, #0
    add x13, sp, #0xa0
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
    ldr x30, [sp, #0xb0]
    ret

wr:
    str x30, [sp, #0xb8]
    ldr x0, [sp, #0x98]
    movz x16, #4
    svc #0x80
    ldr x30, [sp, #0xb8]
    ret

path:  .asciz "/dev/console"
m0:    .ascii "\n<A0>\n"
m1:    .ascii "\n<A1>\n"
m2:    .ascii "\n<A2>\n"
m3:    .ascii "\n<A3>\n"
me:    .ascii "\n<AE>\n"
