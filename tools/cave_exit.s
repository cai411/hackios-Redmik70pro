// cave_exit.s -- 在 libsystem_c _exit 入口记录 exit code 与调用帧到控制台
//
// 站点: 0x187e9ab6c (libsystem_c.dylib _exit 第一条 pacibsp)
//   原指令: 7f2303d5  pacibsp
// 进入时: x0 = exit status, x30 = 调用者返回地址, x29 = 调用者帧指针
// 出口:   b 0x187e9ab70 (原第二条 stp x20,x19,[sp,#-0x20]!)
//
// 输出格式(每次一行):  <EX> <code> <lr0> <lr1> ... <lr8>\n
//   lr0 = x30；lr1..lr8 来自 x29 帧链 [fp+8]，共 8 层

    .text
    .globl _cave
    .p2align 2
_cave:
    sub sp, sp, #0x140
    stp x0, x1, [sp, #0x00]
    stp x2, x3, [sp, #0x10]
    stp x4, x5, [sp, #0x20]
    stp x6, x7, [sp, #0x30]
    stp x8, x9, [sp, #0x40]
    stp x10, x11, [sp, #0x50]
    stp x12, x13, [sp, #0x60]
    stp x14, x15, [sp, #0x70]
    stp x16, x17, [sp, #0x80]
    stp x29, x30, [sp, #0x90]

    // fd = open("/dev/console", O_WRONLY)
    adr x0, devconsole
    mov w1, #1
    mov w2, #0
    mov w16, #5
    svc #0x80
    b.hs Lskip
    mov x10, x0

    // 缓冲区游标
    add x14, sp, #0xD0

    // 写 "<EX> "
    adr x1, tag
    ldr w2, [x1]
    str w2, [x14]
    ldrb w2, [x1, #4]
    strb w2, [x14, #4]
    add x14, x14, #5

    // code
    ldr x13, [sp, #0x00]
    bl hex16
    mov w1, #0x20
    strb w1, [x14], #1

    // lr0
    ldr x13, [sp, #0x98]
    mov x1, #0xFFFF
    movk x1, #0xFFFF, lsl #16
    movk x1, #0xFFFF, lsl #32
    and x13, x13, x1
    bl hex16
    mov w1, #0x20
    strb w1, [x14], #1

    // 帧链
    ldr x9, [sp, #0x90]
    mov x12, #8
Lfr:
    cbz x9, Ldonefr
    tst x9, #0xF
    b.ne Ldonefr
    mov x1, #0x8000
    lsl x1, x1, #32
    cmp x9, x1
    b.hs Ldonefr
    ldr x13, [x9, #8]
    ldr x9, [x9]
    mov x1, #0xFFFF
    movk x1, #0xFFFF, lsl #16
    movk x1, #0xFFFF, lsl #32
    and x13, x13, x1
    bl hex16
    mov w1, #0x20
    strb w1, [x14], #1
    subs x12, x12, #1
    b.ne Lfr

Ldonefr:
    mov w1, #0x0A
    strb w1, [x14], #1
    add x1, sp, #0xD0
    sub x2, x14, x1
    mov x0, x10
    mov w16, #4
    svc #0x80
    mov x0, x10
    mov w16, #6
    svc #0x80

Lskip:
    ldp x29, x30, [sp, #0x90]
    ldp x16, x17, [sp, #0x80]
    ldp x14, x15, [sp, #0x70]
    ldp x12, x13, [sp, #0x60]
    ldp x10, x11, [sp, #0x50]
    ldp x8, x9, [sp, #0x40]
    ldp x6, x7, [sp, #0x30]
    ldp x4, x5, [sp, #0x20]
    ldp x2, x3, [sp, #0x10]
    ldp x0, x1, [sp], #0x140
    nop

hex16:
    mov x15, #60
Lhex:
    lsr x1, x13, x15
    and x1, x1, #0xF
    add x1, x1, #0x30
    cmp x1, #0x39
    b.le Lh1
    add x1, x1, #7
Lh1:
    strb w1, [x14], #1
    subs x15, x15, #4
    b.ge Lhex
    ret

tag:
    .ascii "<EX> "
devconsole:
    .asciz "/dev/console"
