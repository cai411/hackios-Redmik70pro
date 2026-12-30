/* Stand-in for /usr/lib/libobjc-trampolines.dylib.
 *
 * Shape required by libobjc (see dyld_shared_cache_arm64e.01, 0x180424ba8):
 *
 *   Impl  = image offset of _objc_blockTrampolineImpl  (trampoline table)
 *   Start = image offset of _objc_blockTrampolineStart (one past the end)
 *   count = (Start - Impl) / 8 = 0x800 slots
 *
 * libobjc then vm_remaps Count*8 bytes starting at Impl and indexes the copy
 * as pool[index*8].  Because the region is executed, every slot must hold a
 * real 8-byte stub: mov w0,#0 ; ret (= return nil, harmless no-op).
 * Start itself is a real function as well so that dyld keeps both exports
 * ordinary code symbols.
 */

    .section __TEXT,__text
    .p2align 14
    .globl _objc_blockTrampolineImpl
_objc_blockTrampolineImpl:
    .rept 0x800
    mov w0, #0
    ret
    .endr

    .globl _objc_blockTrampolineStart
_objc_blockTrampolineStart:
    mov w0, #0
    ret
    /* keep the end marker strictly inside __TEXT so dyld accepts the export */
    .space 0x100
