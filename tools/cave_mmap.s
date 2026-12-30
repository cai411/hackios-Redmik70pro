// cave_mmap.s -- 用 mmap 自建 trampoline 段，绕开坏掉的 dlsym / getsegmentdata
//
// 站点: 0x180424c08 (libobjc trampoline 装载器里第一条 dlsym 的 setup)
//   原指令: 420100d0  adrp x2, #0x18044e000
// 进入时: x19 = 全局指针, x20 = calloc 出来的 pool 结构, x21 = dlopen 句柄, x22 = 全局
// 出口:   b 0x180424d44  (ldr x16,[x20,#8]! ; cbz -> pool_create ...)
//
// 池字段语义（来自 libobjc 反汇编）:
//   [x20+0x00] = Impl  (__TEXT + 0x4000)
//   [x20+0x08] = Start (__TEXT + 0x4020)  -> (Start-Impl)>>3 = 4 slots = block header qwords
//                 libobjc requires  n <= index <= 0x7ff (0x180424eb4/ec4)
//   [x20+0x10] = __TEXT 基址（pool_create 的 vm_remap 源）
//   [x20+0x18] = __TEXT 大小
//
// 我们的 dylib: file 0x0000 = Mach-O 头, 0x4000 = 0x800 条 8 字节桩, 0x8000 = impl
// mmap 整文件 0xC000 后 base+0x4000 / base+0x8000 正好是桩表与 impl。

    .text
    .globl _cave
    .p2align 2
_cave:
    stp x0, x1, [sp, #-0x60]!
    stp x2, x3, [sp, #0x10]
    stp x4, x5, [sp, #0x20]
    stp x6, x7, [sp, #0x30]
    stp x8, x9, [sp, #0x40]
    str x30, [sp, #0x50]

    // fd = open("/usr/lib/libobjc-trampolines.dylib", O_RDONLY)
    adr x0, path
    mov w1, #0
    mov w16, #5
    svc #0x80
    b.hs 9f
    mov x13, x0

    // mmap(NULL, 0xC000, PROT_READ|PROT_EXEC, MAP_PRIVATE, fd, 0)
    mov x0, #0
    mov x1, #0xc000
    mov w2, #5
    mov w3, #2
    mov x4, x13
    mov x5, #0
    mov w16, #197
    svc #0x80
    b.hs 9f
    mov x9, x0

    // close(fd)
    mov x0, x13
    mov w16, #6
    svc #0x80

    // 填池
    add x10, x9, #0x4000
    str x10, [x20]
    add x10, x9, #0x4000
    add x10, x10, #0x20
    str x10, [x20, #8]
    str x9, [x20, #0x10]
    mov x10, #0xc000
    str x10, [x20, #0x18]
    mov x11, #1
    b 8f

9:  mov x11, #0

8:  // ---- 控制台记录 <M4><8字节base>\n ----
    str x9, [sp, #0x58]
    adr x0, devconsole
    mov w1, #1
    mov w16, #5
    svc #0x80
    b.hs 7f
    mov x12, x0
    adr x0, tag
    mov x2, #4
    b 6f
7:  mov x12, #2
    adr x0, tag
    mov x2, #4

6:  mov x1, x0
    mov x0, x12
    mov w16, #4
    svc #0x80

    cbz x11, 5f
    add x1, sp, #0x58
    mov x2, #8
    mov x0, x12
    mov w16, #4
    svc #0x80

5:  adr x1, nl
    mov x2, #1
    mov x0, x12
    mov w16, #4
    svc #0x80

    // 恢复寄存器
    ldr x30, [sp, #0x50]
    ldp x8, x9, [sp, #0x40]
    ldp x6, x7, [sp, #0x30]
    ldp x4, x5, [sp, #0x20]
    ldp x2, x3, [sp, #0x10]
    ldp x0, x1, [sp], #0x60

    // 回到装载器发布池的位置: 0x180424cb0 = str x17,[x20,#0x18]; adrp x9..; casl x8,x20,[x9]
    // 需要 x8 = 0 (casl 期望值), x17 = __TEXT 大小
    mov x8, #0
    mov x17, #0xc000
    nop

path:
    .asciz "/usr/lib/libobjc-trampolines.dylib"
devconsole:
    .asciz "/dev/console"
tag:
    .ascii "<M4>"
nl:
    .ascii "\n"
