// Block-trampoline stub pool + libobjc allocator replacement.
//
// Assembled with clang -target arm64-apple-ios16.0 -c, then tools/mk_stub_pool.py
// fills every 0xdeadNNNN sentinel word:
//   0xdead0001  bl calloc thunk
//   0xdead0002  bl _Block_copy thunk
//   0xdead0010..0xdead0014   adrp to a cache page (pool / stub table)
//
// All cache addresses are reached with adrp + add, never with movz/movk: the
// dyld shared cache is mapped at a per-process slide, so an absolute constant
// baked into an instruction points at whatever else is mapped there (that is
// what crashed stubpool2: `ldr x20,[x11,#0x850]` with x11 = 0x1edd59000 read
// code bytes). adrp is PC-relative, so it slides with the image.
//
// Layout of the stub table (placed at STUB_VA, .15 zero window):
//   entry i at STUB_VA + i*0x40:
//     adr x10, .        own runtime address
//     b shared          the one thunk that does the work
//   shared (at STUB_VA + 0x4000):
//     index = (own - STUB_VA - slide) >> 6, slot[i]->invoke tail-called with
//     the caller's registers untouched.

        .section __TEXT,__text
        .p2align 2

// ---------------------------------------------------------------- stubs
        .rept 0x100
        .p2align 6
        adr x10, .
        b   shared
        .endr

// ---------------------------------------------------------------- thunk
        .p2align 2
shared:
        .long 0xdead0010                // adrp x12, pool page
        add   x12, x12, #0x850
        ldr   x11, [x12]                // slot array
        .long 0xdead0011                // adrp x9, stub table page
        add   x9, x9, #0
        sub   x10, x10, x9              // index * 0x40
        lsr   x10, x10, #6
        ldr   x9, [x11, x10, lsl #3]
        ldr   x8, [x9, #0x10]
        br    x8

// ---------------------------------------------------------------- allocator
// Replaces 0x180424ba8 (libobjc trampoline allocator). x0 = Block_layout*.
        .p2align 2
allocator:
        stp x29, x30, [sp, #-0x20]!
        stp x19, x20, [sp, #0x10]
        mov x19, x0
        .long 0xdead0012                // adrp x11, pool page
        add x11, x11, #0x850
        ldr x20, [x11]
        cbnz x20, have_pool
        movz w0, #0x808
        movz w1, #0x4242
        .long 0xdead0001                // bl calloc
        mov x20, x0
        .long 0xdead0013                // adrp x11, pool page
        add x11, x11, #0x850
        str x20, [x11]
have_pool:
        mov x0, x19
        .long 0xdead0002                // bl _Block_copy
        ldr x10, [x20, #0x800]
        add x11, x10, #1
        cmp x11, #0x100
        csel x11, xzr, x11, eq
        str x11, [x20, #0x800]
        str x0, [x20, x10, lsl #3]
        .long 0xdead0014                // adrp x9, stub table page
        add x9, x9, #0
        add x9, x9, x10, lsl #6
        mov x0, x9
        ldp x19, x20, [sp, #0x10]
        ldp x29, x30, [sp], #0x20
        ret
