/* Diagnostic build: same as the working tramp7 shape (tiny real functions in
 * __TEXT,__text, __TEXT vmsize 0x4000) so we can A/B the dylib geometry
 * against the 0xC000 table build.  count = (Start-Impl)/8 = 1 here, which is
 * expected to crash later inside libobjc's pool code -- that crash is proof
 * that dyld resolved both symbols.
 */

    .section __TEXT,__text
    .p2align 4
    .globl _objc_blockTrampolineImpl
_objc_blockTrampolineImpl:
    mov w0, #0
    ret

    .globl _objc_blockTrampolineStart
_objc_blockTrampolineStart:
    mov w0, #0
    ret
