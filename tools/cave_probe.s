// Probe v6: is dlsym broken for every dylib loaded from the file system, or
// only for ours?
//
// We ignore the handle libobjc obtained and instead dlopen a real Apple dylib
// that sits in the image (/usr/lib/libRPAC.dylib, RTLD_NOW|RTLD_LOCAL), then do
// exactly one dlsym of "_malloc" through that handle.  RTLD_FIRST is
// deliberately not used, so the lookup is allowed to walk libRPAC's libSystem
// dependency - a NULL therefore means dyld's symbol lookup does not work for
// file-system images at all.
//
// The record is printed through libobjc's message helper, which does not return
// (its text becomes the OS_REASON_OBJC payload).
//
// Call sites are 0xdeadNNNN sentinels rewritten by tools/patch_probe.py.
    .text
    .globl _probe
_probe:
    stp     x29, x30, [sp, #-0x10]!
    mov     x29, sp

    adr     x0, s_path
    mov     w1, #6                  // RTLD_NOW | RTLD_LOCAL
    .long 0xdead0001                // bl  0x188138320  dlopen
    cbz     x0, 3f

    adr     x1, s_malloc
    .long 0xdead0002                // bl  0x18046058c  dlsym
    cbz     x0, 2f

    adr     x0, s_ok
    b       4f
2:  adr     x0, s_null
    b       4f
3:  adr     x0, s_nodl
4:  .long 0xdead0003                // bl  0x180432620  print (does not return)
    ldp     x29, x30, [sp], #0x10
    str     x20, [sp]
    .long 0xdead0004                // b   0x180425000  fatal path

s_path:
    .asciz  "/usr/lib/libRPAC.dylib"
    .balign 8
s_malloc:
    .asciz  "_malloc"
    .balign 8
s_ok:
    .asciz  "PV6 rpac-malloc=1"
    .balign 8
s_null:
    .asciz  "PV6 rpac-malloc=0"
    .balign 8
s_nodl:
    .asciz  "PV6 rpac-nodlopen"
    .balign 8
