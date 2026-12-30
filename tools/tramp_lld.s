/* Minimal /usr/lib/libobjc-trampolines.dylib built with clang + ld64.lld.
 *
 * libobjc's trampoline allocator does:
 *   handle = dlopen("/usr/lib/libobjc-trampolines.dylib", RTLD_LAZY|RTLD_LOCAL|RTLD_FIRST)
 *   impl   = dlsym(handle, "_objc_blockTrampolineImpl")
 *   start  = dlsym(handle, "_objc_blockTrampolineStart")
 *   count  = (start - impl) >> 3
 * so Start must sit exactly 0x4000 bytes after Impl (count = 0x800).
 * Linked with -adhoc_codesign + chained fixups so dyld can bind and export.
 */
        .section __TEXT,__text,regular,pure_instructions
        .globl  _objc_blockTrampolineImpl
        .p2align 12
_objc_blockTrampolineImpl:
        ret
        .space  0x3ffc
        .globl  _objc_blockTrampolineStart
        .p2align 12
_objc_blockTrampolineStart:
        ret
        .globl  _hakios_probe_sym
_hakios_probe_sym:
        ret
        .space  0xff8
