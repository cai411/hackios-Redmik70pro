.text
.globl _objc_blockTrampolineImpl
_objc_blockTrampolineImpl:
    adr x9, .
    b _impl
_impl:
    ret
.globl _objc_blockTrampolineStart
_objc_blockTrampolineStart:
    ret

